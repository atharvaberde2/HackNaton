"""Generate a step-by-step protocol grounded in real published methodology.

Pulls candidate protocols from protocols.io / bio-protocol / Nature Protocols /
JOVE / OpenWetWare via Exa, plus verbatim methods excerpts from Europe PMC.

The LLM is required to:
  - quote a verbatim source_excerpt for methods-heavy steps
  - list adaptations explicitly (parameter changes vs. the source)
  - cite 2–4 grounded refs per methods step (composite citation)
"""
from app.llm import chat_json
from app.logging_utils import log
from app.pipeline.feedback_store import get_relevant_feedback, render_few_shot_block

PROTOCOL_PROMPT = """You are a senior PI writing an executable wet-lab protocol for an experiment that a junior scientist will run starting Monday.

{feedback_block}PARSED HYPOTHESIS:
- intervention   : {intervention}
- comparator     : {comparator}
- model_system   : {model_system}
- outcome_metric : {outcome_metric}
- threshold      : {threshold}
- mechanism      : {mechanism}
- domain         : {domain}

ORIGINAL HYPOTHESIS:
{hypothesis}

REAL PUBLISHED PROTOCOL REFERENCES (you MUST cite these — do not invent methodology):
{references}

CITATION RULES — these are mandatory:
- For EACH step, look at the references above and decide which (if any) is most relevant.
- For methods-heavy steps (centrifugation, lysis, qPCR, fixation, staining, electroporation,
  cryopreservation, cell culture handling, etc.) cite 2–4 references that all contribute
  relevant detail. Real wet-lab protocols always carry composite citation (a technique sketch
  appears in multiple methods papers; cite the ones that match your conditions).
- A reference is "relevant" if it covers the same intervention class, the same model system,
  or the same readout — not just a vague topical match.
- If at least one reference is relevant, you MUST list its index in `grounded_refs` AND
  reference it inline in the description like "(ref 2)" or "(refs 1, 3)".
- If literally none of the references are relevant to a step (e.g. a generic preparation),
  leave `grounded_refs` empty. Do NOT fabricate citations.

VERBATIM-EXCERPT RULES — these are also mandatory:
- For each methods-heavy step, pick the SINGLE most relevant reference and copy a verbatim
  sentence (≤ 350 chars) from its EXCERPT/METHODS section into `source_excerpt`. Set
  `source_ref_index` to that reference's 1-based index.
- For setup / generic steps where no excerpt fits, set `source_excerpt: ""` and `source_ref_index: null`.
- In `adaptations`, list every parameter you changed vs. the verbatim source ("Used 10% w/v
  trehalose instead of 5% in the source", "Substituted HeLa for Jurkat", "Reduced spin time
  to 5 min from 10 min"). Empty list if step is verbatim or generic.

Write a complete protocol the lab can follow. Be specific:
- Real concentrations (e.g. "10% w/v trehalose in 90% FBS / 5% DMSO"), volumes, temperatures, incubation times
- Centrifugation in × g (with rotor type), not RPM
- Buffer pH inside the buffer's useful range
- Realistic timing per step
- Names the critical parameters that, if wrong, will sink the experiment

Return ONLY valid JSON in this shape:
{{
  "steps": [
    {{
      "step": 1,
      "title": "<short label>",
      "description": "<2-4 sentences with concrete reagents, volumes, conditions, and inline ref citations like (ref 1) when applicable>",
      "duration_minutes": <int or null>,
      "critical_parameters": ["<parameter that must be controlled>", "..."],
      "grounded_refs": [<reference indices cited in this step's description>],
      "source_excerpt": "<verbatim ≤350-char quote from the source ref's excerpt/methods, or empty>",
      "source_ref_index": <1-based ref index the excerpt was lifted from, or null>,
      "adaptations": ["<parameter change vs. source>", "..."]
    }}
  ]
}}

Aim for 6-12 steps. The first step should be preparation/setup; the last should be readout/measurement.
"""


def _format_refs(refs: list[dict]) -> str:
    if not refs:
        return "  [No published protocol references retrieved — write a generic methodology and leave grounded_refs / source_excerpt / source_ref_index empty.]"
    lines = []
    for i, r in enumerate(refs):
        body = r.get("methods_excerpt") or r.get("snippet") or ""
        body = body[:1200]
        line = (
            f"  [{i+1}] {r.get('source','other')}: {r.get('title','(untitled)')}\n"
            f"      URL: {r.get('url','')}\n"
        )
        if r.get("doi"):
            line += f"      DOI: {r['doi']}\n"
        line += f"      EXCERPT: {body}"
        lines.append(line)
    return "\n".join(lines)


def synthesize_protocol(hypothesis: str, parsed: dict, references: list[dict] | None = None) -> dict:
    """Returns {steps: [...], references: [...]} where references are echoed back
    so callers can render them alongside the protocol."""
    refs = references or []
    feedback = get_relevant_feedback(parsed, "protocol", limit=4)
    fb_block = render_few_shot_block(feedback)
    if fb_block:
        fb_block = fb_block + "\n"
    log("protocol", f"generating protocol with {len(refs)} grounding refs, {len(feedback)} prior corrections")

    result = chat_json(
        PROTOCOL_PROMPT.format(
            hypothesis=hypothesis,
            references=_format_refs(refs),
            feedback_block=fb_block,
            **{k: parsed.get(k, "unspecified") for k in
               ("intervention", "comparator", "model_system", "outcome_metric",
                "threshold", "mechanism", "domain")},
        ),
        stage="protocol",
    )

    raw_steps = result.get("steps") or []
    steps = []
    for i, s in enumerate(raw_steps, 1):
        if not isinstance(s, dict):
            continue
        grounded_idxs: list[int] = []
        for r in (s.get("grounded_refs") or []):
            try:
                ri = int(r)
                if 1 <= ri <= len(refs):
                    grounded_idxs.append(ri)
            except (TypeError, ValueError):
                continue

        # source_excerpt + source_ref_index
        excerpt = str(s.get("source_excerpt", "") or "").strip()
        if len(excerpt) > 350:
            excerpt = excerpt[:347].rstrip() + "…"
        sri_raw = s.get("source_ref_index")
        source_ref_index: int | None = None
        try:
            if sri_raw is not None:
                v = int(sri_raw)
                if 1 <= v <= len(refs):
                    source_ref_index = v
        except (TypeError, ValueError):
            source_ref_index = None
        if not excerpt:
            source_ref_index = None

        adaptations = [str(a).strip() for a in (s.get("adaptations") or []) if str(a).strip()]

        steps.append({
            "step": int(s.get("step", i)),
            "title": str(s.get("title", "")).strip() or f"Step {i}",
            "description": str(s.get("description", "")).strip(),
            "duration_minutes": s.get("duration_minutes") if isinstance(s.get("duration_minutes"), int) else None,
            "critical_parameters": [str(p) for p in (s.get("critical_parameters") or []) if str(p).strip()],
            "grounded_refs": grounded_idxs,
            "source_excerpt": excerpt,
            "source_ref_index": source_ref_index,
            "adaptations": adaptations,
        })

    cited = sum(1 for s in steps if s["grounded_refs"])
    excerpted = sum(1 for s in steps if s["source_excerpt"])
    log("protocol", f"→ {len(steps)} steps | {cited} cite refs | {excerpted} carry verbatim excerpt")
    return {"steps": steps, "references": refs}
