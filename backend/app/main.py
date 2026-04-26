"""
SourceChain API — Phase 1 orchestrator.

Phase 1 (verdict) runs with a hard architectural invariant: the supportive
bucket and the refutative bucket are kept strictly separate from query
generation through to the LLM judge. They are never merged into a single
list. Phase 2 (genealogy) is not yet implemented — `include_timeline` is
accepted but always returns `timeline: null` for now.
"""
from dotenv import load_dotenv
load_dotenv()

import os
# Bridge our .env name to the names HuggingFace libs expect.
_hf_token = os.environ.get("HUGGINGFACE_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
if _hf_token:
    os.environ.setdefault("HF_TOKEN", _hf_token)
    os.environ.setdefault("HUGGING_FACE_HUB_TOKEN", _hf_token)

import time
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.logging_utils import log
from app.models.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    Verdict,
    RetrievalStats,
)
from app.pipeline.decomposer import decompose
from app.pipeline.query_generator import generate_queries
from app.pipeline.retrievers.web_retriever import retrieve_web_both_sides
from app.pipeline.retrievers.scholarly_retriever import retrieve_scholarly_both_sides
from app.pipeline.reranker import rerank_side
from app.pipeline.reported_speech_filter import classify_chunks
from app.pipeline.authority_scorer import score_chunk
from app.pipeline.llm_judge import judge
from app.pipeline.aggregator import aggregate_sub_claim, aggregate_overall

from app.models.plan_schemas import PlanRequest, ExperimentPlan, FeedbackRequest, FeedbackEntry
from app.pipeline.hypothesis_parser import parse_hypothesis
from app.pipeline.literature_qc import run_literature_qc
from app.pipeline.protocol_synthesizer import synthesize_protocol
from app.pipeline.materials_resolver import resolve_materials
from app.pipeline.timeline_planner import plan_timeline
from app.pipeline.budget_estimator import estimate_budget
from app.pipeline.validation_designer import design_validation
from app.pipeline.grounding.protocol_grounder import find_protocols
from app.pipeline.grounding.europepmc_methods import search_methods as search_europepmc_methods
from app.pipeline.grounding.atcc_pricer import price_atcc_materials
from app.pipeline.feedback_store import add_feedback, list_feedback
from app.pipeline.realism_linter import lint_plan
from app.pipeline.rrid_helper import annotate_materials_with_rrid_stub
from app.pipeline.claim_tracing import trace_hypothesis
from app.pipeline.feasibility import run_feasibility_checks
from app.pipeline.synopsis_writer import write_synopsis
from app.pipeline.effect_size_extractor import extract_effect_sizes
from app.pipeline.miqe_critic import critique_compliance
from app.pipeline.workforce_planner import plan_workforce
from app.pipeline.narrative_writer import write_narrative
from app.pipeline.ctg_builder import build_ctg
from app.pipeline.risk_register import build_risk_register, build_method_checklist

app = FastAPI(
    title="SourceChain API",
    description="Experiment planning + adversarial fact-checking.",
    version="3.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def log_sources(stage: str, stance: str, sources: list[dict]):
    log(stage, f"{stance} → {len(sources)} sources")

    for i, s in enumerate(sources, 1):
        log(
            stage,
            f"{stance} [{i}] url={s.get('url','')} "
            f"| doi={s.get('doi','')} "
            f"| pmid={s.get('pmid','')} "
            f"| pmcid={s.get('pmcid','')} "
            f"| title={(s.get('title','') or '')[:100]!r}"
        )

def log_chunk_set(stage: str, stance: str, chunks: list[dict]):
    log(stage, f"{stance} → {len(chunks)} chunks")

    for i, c in enumerate(chunks, 1):
        preview = (c.get("chunk_text", "") or "")[:220].replace("\n", " ")
        log(
            stage,
            f"{stance} [{i}] "
            f"key={c.get('_source_key', '')} "
            f"| speech={c.get('speech_type', '')} "
            f"| url={c.get('url', '')} "
            f"| text={preview!r}"
        )

def enrich_side(chunks: list[dict], stance: str) -> list[dict]:
    if not chunks:
        log("enrich", f"{stance} no chunks to enrich")
        return []

    texts = [c.get("chunk_text", "") for c in chunks]
    labels = classify_chunks(texts)

    out = []
    for i, (c, st) in enumerate(zip(chunks, labels), 1):
        url = c.get("url", "")
        source_type = c.get("source_type", "unknown")
        chunk_preview = (c.get("chunk_text", "") or "")[:180].replace("\n", " ")

        log(
            "enrich",
            f"{stance} chunk {i} | label={st} | source_type={source_type} | url={url} | text={chunk_preview!r}"
        )

        if st == "REPORTING":
            log("enrich", f"{stance} chunk {i} DROPPED")
            continue

        scores = score_chunk(url, c.get("source_type", "blog"), st)

        log(
            "enrich",
            f"{stance} chunk {i} KEPT | source_prior={scores.get('source_prior')} "
            f"| evidence_prior={scores.get('evidence_prior')} | weight={scores.get('weight')}"
        )

        out.append({**c, "stance": stance, "speech_type": st, **scores})

    log("enrich", f"{stance} kept {len(out)} / {len(chunks)} chunks")
    return out

def _direction_mismatch(chunk: dict, side: str) -> bool:
    text = (chunk.get("chunk_text", "") or "").lower()

    supportive_markers = [
        "increased risk", "increase the risk", "increases the risk",
        "positive association", "associated with increased",
        "higher risk", "elevated risk",
        "causal relationship", "carcinogenic",
        "promote cancer", "promotes cancer", "raises risk"
    ]

    refuting_markers = [
        "no association", "not associated", "inverse association",
        "reduced risk", "reduce the risk", "reduces the risk",
        "lower risk", "protective effect", "protective",
        "prevented", "prevents", "prevent",
        "inconclusive", "inconsistent", "null findings",
        "decrease the risk", "decreases the risk"
    ]

    has_support = any(m in text for m in supportive_markers)
    has_refute = any(m in text for m in refuting_markers)

    if side == "SUPPORTS":
        return has_refute and not has_support

    if side == "REFUTES":
        return has_support and not has_refute

    return False

def _to_evidence_chunk(c: dict, idx: int) -> dict:
    """Coerce a working chunk dict into the EvidenceChunk schema shape."""
    return {
        "id":             f"{idx}-{hash(c.get('url', '') + c.get('chunk_text', '')) & 0xffff:x}",
        "url":            c.get("url", ""),
        "text":           c.get("chunk_text", ""),
        "source_type":    c.get("source_type", "blog"),
        "stance":         c.get("stance", "NEUTRAL"),
        "speech_type":    c.get("speech_type", "CONDITIONAL"),
        "source_prior":   float(c.get("source_prior", 0.2)),
        "evidence_prior": float(c.get("evidence_prior", 0.3)),
        "weight":         float(c.get("weight", 0.0)),
    }


async def process_sub_claim(sub_claim: str) -> dict:
    """
    Two-sided adversarial pipeline for one atomic sub-claim.

    query-gen → parallel retrieval (both sides) → per-side rerank →
    per-side enrich → LLM judgment → aggregated result.

    The supportive and refutative buckets never merge until they are
    passed as separate arguments to judge().
    """
    log("pipeline", f"▶ sub-claim: {sub_claim!r}")

    # 1. Generate queries (one per side + neutral)
    queries = await asyncio.to_thread(generate_queries, sub_claim)

    # 2. Fire web + scholarly retrieval for BOTH sides simultaneously (4 fan-outs).
    log("pipeline", "retrieving web + scholarly in parallel (both sides)")
    web_raw, scholarly_raw = await asyncio.gather(
        retrieve_web_both_sides(queries),
        retrieve_scholarly_both_sides(queries, sub_claim),
    )

    # ✅ NOW you can log
    log_sources("raw_web", "SUPPORTS", web_raw["supportive"])
    log_sources("raw_web", "REFUTES", web_raw["refutative"])

    log_sources("raw_scholarly", "SUPPORTS", scholarly_raw["supportive"])
    log_sources("raw_scholarly", "REFUTES", scholarly_raw["refutative"])

    # 3. Merge web + scholarly within each side. NEVER merge across sides.
    sup_raw = web_raw["supportive"] + scholarly_raw["supportive"]
    ref_raw = web_raw["refutative"] + scholarly_raw["refutative"]
    log_sources("merged", "SUPPORTS", sup_raw)
    log_sources("merged", "REFUTES", ref_raw)
    log("pipeline", f"merged per-side totals: sup={len(sup_raw)}  ref={len(ref_raw)}")

    # 4. Rerank each side independently.
    log("rerank", f"reranking SUPPORTS side ({len(sup_raw)} sources)")
    sup_chunks = await asyncio.to_thread(rerank_side, sub_claim, sup_raw)
    for i, c in enumerate(sup_chunks, 1):
        log("reranked", f"SUPPORTS [{i}] key={c.get('_source_key')} | url={c.get('url')}")
    log("rerank", f"reranking REFUTES side ({len(ref_raw)} sources)")
    ref_chunks = await asyncio.to_thread(rerank_side, sub_claim, ref_raw)
    for i, c in enumerate(ref_chunks, 1):
        log("reranked", f"REFUTES [{i}] key={c.get('_source_key')} | url={c.get('url')}")

    # 5. Enrich — classify speech type, score authority, drop REPORTING.
    log("pipeline", "enriching both sides (speech-type + authority)")
    sup_enriched = await asyncio.to_thread(enrich_side, sup_chunks, "SUPPORTS")
    ref_enriched = await asyncio.to_thread(enrich_side, ref_chunks, "REFUTES")

    log_chunk_set("selected_after_enrich", "SUPPORTS", sup_enriched)
    log_chunk_set("selected_after_enrich", "REFUTES", ref_enriched)

    # 🔴 STANCE-MISMATCH DEBUG BLOCK
    clean_sup = []
    for c in sup_enriched:
        if _direction_mismatch(c, "SUPPORTS"):
            log("stance_mismatch", f"SUPPORTS dropped: {c.get('url')}")
            continue
        clean_sup.append(c)

    clean_ref = []
    for c in ref_enriched:
        if _direction_mismatch(c, "REFUTES"):
            log("stance_mismatch", f"REFUTES dropped: {c.get('url')}")
            continue
        clean_ref.append(c)

    sup_enriched = clean_sup
    ref_enriched = clean_ref

    # CROSS-SIDE DEDUPE
    # If the same source appears in both sides, keep it only in REFUTES.
    ref_keys = {
        c.get("_source_key", "")
        for c in ref_enriched
        if c.get("_source_key")
    }

    clean_sup = []
    for c in sup_enriched:
        key = c.get("_source_key", "")
        if key and key in ref_keys:
            log("cross_dedupe", f"SUPPORTS dropped because also in REFUTES: {c.get('url')}")
            continue
        clean_sup.append(c)

    sup_enriched = clean_sup

    # 🔴 OVERLAP DEBUG BLOCK
    sup_keys = {c.get("_source_key", "") for c in sup_enriched if c.get("_source_key")}
    ref_keys = {c.get("_source_key", "") for c in ref_enriched if c.get("_source_key")}

    overlap = sup_keys & ref_keys

    log("overlap", f"count={len(overlap)}")

    for key in overlap:
        log("overlap", f"shared source: {key}")

    # 6. LLM judge sees both labelled sides as separate sections.
    llm_result = await asyncio.to_thread(judge, sub_claim, sup_enriched, ref_enriched)

    # 7. Aggregate: authority + asymmetry validators modulate confidence.
    log("aggregate", f"aggregating sub-claim: {sub_claim!r}")
    agg = aggregate_sub_claim(
        sub_claim=sub_claim,
        llm_result=llm_result,
        supporting=sup_enriched,
        refuting=ref_enriched,
        sch_sup=len(scholarly_raw["supportive"]),
        sch_ref=len(scholarly_raw["refutative"]),
    )

    agg["supporting_chunks"] = [_to_evidence_chunk(c, i) for i, c in enumerate(sup_enriched)]
    agg["refuting_chunks"]   = [_to_evidence_chunk(c, i) for i, c in enumerate(ref_enriched)]
    agg["_web_sup_yield"]    = len(web_raw["supportive"])
    agg["_web_ref_yield"]    = len(web_raw["refutative"])
    return agg


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest):
    start = time.time()
    log("analyze", f"━━━ /analyze received: {request.text!r}")

    claim = request.text.strip()
    log("analyze", f"processing claim directly: {claim!r}")

    result = await process_sub_claim(claim)
    p1_results = [result]

    overall_verdict_str = result["verdict"]
    overall_confidence = result["confidence"]
    log("analyze", f"overall → verdict={overall_verdict_str}  confidence={overall_confidence:.2f}")

    stats = RetrievalStats(
        web_supportive_yield=sum(r.get("_web_sup_yield", 0) for r in p1_results),
        web_refutative_yield=sum(r.get("_web_ref_yield", 0) for r in p1_results),
        scholarly_supportive_yield=sum(r["scholarly_sup_yield"] for r in p1_results),
        scholarly_refutative_yield=sum(r["scholarly_ref_yield"] for r in p1_results),
    )

    refuting_source_ids = [
        c["url"] for r in p1_results for c in r["refuting_chunks"] if c.get("url")
    ]

    latency_ms = int((time.time() - start) * 1000)
    log("analyze", f"━━━ done in {latency_ms} ms")

    return AnalyzeResponse(
        claim=request.text,
        sub_claims=p1_results,
        overall_verdict=Verdict(overall_verdict_str),
        overall_confidence=round(overall_confidence, 3),
        retrieval_stats=stats,
        refuting_source_ids=refuting_source_ids,
        timeline=None,  # Phase 2 not yet implemented
        latency_ms=latency_ms,
        cost_usd=0.0,
    )


def _build_query_for_pmc(parsed: dict) -> str:
    parts = [parsed.get("intervention", ""), parsed.get("model_system", ""),
             parsed.get("outcome_metric", "")]
    return " ".join(p for p in parts if p and p != "unspecified").strip()


@app.post("/plan", response_model=ExperimentPlan)
async def plan(request: PlanRequest):
    """Turn a scientific hypothesis into a runnable experiment plan grounded in
    real published protocols, real supplier catalog numbers + prices, an
    adversarial 5-axis hypothesis trace, feasibility checks, and a study
    design synopsis."""
    start = time.time()
    hypothesis = request.hypothesis.strip()
    log("plan", f"━━━ /plan received: {hypothesis!r}")

    parsed = await asyncio.to_thread(parse_hypothesis, hypothesis)

    # Stage 1 (parallel): lit QC, protocol grounding (Exa), Europe PMC methods, and
    # adversarial hypothesis trace all fire at once.
    pmc_query = _build_query_for_pmc(parsed) or hypothesis
    qc, protocol_refs_exa, pmc_refs, hyp_trace = await asyncio.gather(
        run_literature_qc(hypothesis, parsed),
        find_protocols(parsed, hypothesis),
        search_europepmc_methods(pmc_query),
        trace_hypothesis(hypothesis, parsed),
    )

    # Merge protocol refs: prefer Europe PMC entries (they carry verbatim methods_excerpt)
    # interleaved with Exa hits.
    pmc_as_refs = [
        {
            "source": "europepmc",
            "title": p["title"],
            "url": p["url"],
            "doi": p.get("doi", ""),
            "snippet": (p.get("methods_excerpt") or "")[:500],
            "methods_excerpt": p.get("methods_excerpt", ""),
        }
        for p in (pmc_refs or [])
        if p.get("methods_excerpt")
    ]
    protocol_refs = (pmc_as_refs + (protocol_refs_exa or []))[:8]

    # Stage 2: protocol synthesis — now sees verbatim methods excerpts.
    protocol = await asyncio.to_thread(synthesize_protocol, hypothesis, parsed, protocol_refs)

    # Stage 3: materials, timeline, validation in parallel.
    materials, timeline, validation = await asyncio.gather(
        resolve_materials(parsed, protocol["steps"]),
        asyncio.to_thread(plan_timeline, parsed, protocol["steps"]),
        asyncio.to_thread(design_validation, hypothesis, parsed),
    )

    # RRID stubs + ATCC live pricing.
    annotate_materials_with_rrid_stub(materials)
    materials = await price_atcc_materials(materials)

    # Stage 4: synopsis, MIQE compliance, effect-size, feasibility, realism linter — all parallel.
    qc_candidates_for_effect = []
    for r in (qc.get("references") or [])[:10]:
        qc_candidates_for_effect.append({
            "title": r.get("title", ""),
            "abstract": r.get("similarity_note", ""),
            "url": r.get("url", ""),
            "year": r.get("year"),
        })
    # Also feed any abstracts surfaced by the trace's top evidence.
    trace_evidence_flat = []
    for sc in (hyp_trace.get("sub_claims") or []):
        for e in (sc.get("top_evidence") or [])[:2]:
            trace_evidence_flat.append({
                "quote": e.get("quote", ""),
                "source_url": e.get("source_url", ""),
                "source_title": e.get("source_title", ""),
            })

    synopsis_task = asyncio.to_thread(write_synopsis, hypothesis, parsed, validation, protocol["steps"])
    miqe_task = asyncio.to_thread(critique_compliance, parsed, protocol["steps"], validation)
    effect_task = asyncio.to_thread(extract_effect_sizes, parsed, qc_candidates_for_effect, trace_evidence_flat)
    feasibility_task = run_feasibility_checks(parsed, materials, protocol_refs)
    workforce_task = asyncio.to_thread(plan_workforce, parsed, protocol["steps"], timeline)

    synopsis, compliance, effect_size, feasibility_flags, workforce = await asyncio.gather(
        synopsis_task, miqe_task, effect_task, feasibility_task, workforce_task,
    )

    # Merge effect_size into hypothesis_trace (the schema places it there).
    if effect_size:
        hyp_trace["effect_size"] = effect_size

    # Realism linter (synchronous, fast).
    realism_flags = lint_plan(parsed, protocol["steps"], materials, validation)

    # Risk register depends on realism + feasibility + trace; narrative depends on trace + protocol + validation.
    # Both are LLM calls — run them in parallel.
    risk_task = asyncio.to_thread(
        build_risk_register, parsed, protocol["steps"], validation,
        realism_flags, feasibility_flags, hyp_trace,
    )
    narrative_task = asyncio.to_thread(
        write_narrative, hypothesis, parsed, qc, hyp_trace, protocol["steps"], validation,
    )
    risk_register, narrative = await asyncio.gather(risk_task, narrative_task)

    # CTG is a pure-function build over the trace + validation.
    ctg = build_ctg(hypothesis, parsed, hyp_trace, validation)

    budget = estimate_budget(materials, timeline)

    grounded_materials = sum(1 for m in materials if not m.get("catalog_unverified"))
    grounded_steps = sum(1 for s in protocol["steps"] if s.get("grounded_refs"))
    priced_real = sum(1 for m in materials if m.get("unit_price_source") and m["unit_price_source"] != "llm_estimate")

    by_source: dict[str, int] = {}
    for m in materials:
        src = m.get("unit_price_source") or "llm_estimate"
        by_source[src] = by_source.get(src, 0) + 1

    warnings = []
    if qc["signal"] == "exact_match_found":
        warnings.append("Literature QC found an exact match — review prior work before running this experiment.")
    if grounded_materials < len(materials):
        warnings.append(
            f"{len(materials) - grounded_materials} of {len(materials)} materials could not be matched to a "
            f"real supplier product page; those entries fall back to LLM-suggested catalog numbers and need verification."
        )
    if not protocol_refs:
        warnings.append("No published protocol references were retrieved; protocol steps are not grounded in a specific publication.")
    if not protocol["steps"]:
        warnings.append("Protocol synthesis returned no steps — re-run or refine the hypothesis.")
    if hyp_trace.get("weakest_axis_callout"):
        # Surface the weakest-axis callout as a top-level warning too.
        warnings.append(hyp_trace["weakest_axis_callout"])
    blocking_feas = [f for f in feasibility_flags if f.get("blocking")]
    if blocking_feas:
        warnings.append(
            f"Feasibility check found {len(blocking_feas)} blocking issue(s): "
            + "; ".join(f["message"] for f in blocking_feas[:2])
        )

    latency_ms = int((time.time() - start) * 1000)
    log("plan", f"━━━ done in {latency_ms} ms | "
        f"materials grounded={grounded_materials}/{len(materials)} | "
        f"priced_real={priced_real}/{len(materials)} | "
        f"protocol steps cited={grounded_steps}/{len(protocol['steps'])} | "
        f"weakest_axis={hyp_trace.get('weakest_axis')}")

    return ExperimentPlan(
        hypothesis=hypothesis,
        parsed=parsed,
        literature_qc=qc,
        protocol=protocol,
        materials=materials,
        budget=budget,
        timeline=timeline,
        validation=validation,
        latency_ms=latency_ms,
        warnings=warnings,
        grounding={
            "materials_grounded": grounded_materials,
            "materials_total": len(materials),
            "protocol_refs": len(protocol_refs),
            "protocol_steps_cited": grounded_steps,
            "protocol_steps_total": len(protocol["steps"]),
        },
        realism_flags=realism_flags,
        pricing={
            "priced_real": priced_real,
            "priced_total": len(materials),
            "by_source": by_source,
        },
        hypothesis_trace=hyp_trace,
        feasibility_flags=feasibility_flags,
        synopsis=synopsis,
        compliance=compliance,
    )


@app.post("/feedback")
def post_feedback(req: FeedbackRequest):
    """Store a scientist correction. The next /plan call for a similar
    experiment will inject this as a few-shot example into the relevant generator."""
    new_id = add_feedback(
        hypothesis=req.hypothesis,
        parsed=req.parsed.model_dump(),
        section=req.section,
        original=req.original,
        correction=req.correction,
        rationale=req.rationale,
        scientist_id=req.scientist_id,
    )
    return {"id": new_id, "stored": True, "section": req.section}


@app.get("/feedback", response_model=list[FeedbackEntry])
def get_feedback(limit: int = 50):
    """List the most recent stored corrections (for the review UI)."""
    return list_feedback(limit=limit)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/plan/demo-loop")
async def plan_demo_loop():
    """Hardcoded learning-loop demo. Returns Plan A (with a known weak step) and
    Plan B (with the scientist correction applied). Pure-function — no LLM calls,
    no network. Used by the front-end's `Demo learning loop` screen."""
    plan_a_step = {
        "step": 2,
        "title": "Prepare cryoprotective medium",
        "description": (
            "Mix 5% w/v trehalose in 95% FBS with 5% DMSO. Equilibrate at 4 °C for 10 min "
            "before adding to cells (ref 1)."
        ),
        "duration_minutes": 15,
        "critical_parameters": ["trehalose concentration", "DMSO concentration"],
        "grounded_refs": [1],
        "source_excerpt": (
            "Cells were resuspended in freezing medium consisting of 90% FBS / 10% DMSO and "
            "transferred to a controlled-rate freezing container."
        ),
        "source_ref_index": 1,
        "adaptations": ["Substituted 5% trehalose for part of the FBS"],
    }
    plan_b_step = {
        "step": 2,
        "title": "Prepare cryoprotective medium",
        "description": (
            "Mix 10% w/v trehalose with 5% DMSO in 85% FBS. Equilibrate at 4 °C for 10 min "
            "before adding to cells (refs 1, 2). Reflects scientist correction stored in the "
            "feedback flywheel."
        ),
        "duration_minutes": 15,
        "critical_parameters": [
            "trehalose concentration ≥ 10% w/v",
            "DMSO concentration 5%",
            "equilibration time at 4 °C",
        ],
        "grounded_refs": [1, 2],
        "source_excerpt": (
            "Cells were resuspended in freezing medium consisting of 90% FBS / 10% DMSO and "
            "transferred to a controlled-rate freezing container."
        ),
        "source_ref_index": 1,
        "adaptations": [
            "Increased trehalose to 10% w/v (per scientist correction)",
            "Held DMSO at 5% to limit cytotoxicity",
        ],
    }
    correction = {
        "section": "protocol",
        "original": (
            "Mix 5% w/v trehalose in 95% FBS with 5% DMSO. Equilibrate at 4 °C for 10 min "
            "before adding to cells (ref 1)."
        ),
        "correction": (
            "Use 10% w/v trehalose, reduce DMSO to 5%. Reason: 5% trehalose alone is "
            "insufficient for HeLa membrane stabilization at low temperature."
        ),
        "rationale": (
            "Empirical from prior cryopreservation runs — 5% w/v trehalose without higher DMSO "
            "drops post-thaw viability ~12pp below the 10% trehalose / 5% DMSO baseline."
        ),
        "scientist_id": "demo",
    }
    return {
        "hypothesis": (
            "Replacing sucrose with trehalose as a cryoprotectant in the freezing medium will "
            "increase post-thaw viability of HeLa cells by at least 15 percentage points "
            "compared to the standard DMSO protocol."
        ),
        "plan_a_step": plan_a_step,
        "plan_b_step": plan_b_step,
        "correction": correction,
    }
