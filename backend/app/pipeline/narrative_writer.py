"""PhD-style proposal narrative writer.

Reads the assembled plan (parsed hypothesis, lit QC, hypothesis trace, protocol,
validation, risk register where present) and produces a Nature/Science-style
proposal narrative. The reader should be able to drop this verbatim into the
significance / approach / expected-outcomes sections of an NIH or NSF proposal.

Structure:
  - title       — declarative project title (≤ 120 chars)
  - abstract    — ≤ 250 words, executive summary
  - sections    — Background, Hypothesis, Mechanism, Approach, Expected Outcomes,
                  Limitations, Significance
  - conclusion  — one paragraph: what success looks like + why it advances the field
"""
from app.llm import chat_json
from app.logging_utils import log

REQUIRED_SECTIONS = (
    "Background", "Hypothesis", "Mechanism", "Approach",
    "Expected Outcomes", "Limitations", "Significance",
)

PROMPT = """You are a senior PI drafting the narrative sections of a research proposal that will be reviewed by an NIH / NSF / Wellcome Trust panel. The reader is a PhD scientist — write in publication-quality prose, not bullet points. Defend every claim. Connect theory → mechanism → experiment → expected outcome.

PARSED HYPOTHESIS:
- intervention   : {intervention}
- comparator     : {comparator}
- model_system   : {model_system}
- outcome_metric : {outcome_metric}
- threshold      : {threshold}
- mechanism      : {mechanism}
- domain         : {domain}

ORIGINAL HYPOTHESIS:
{hypothesis}

LITERATURE QC SIGNAL: {lit_signal}
LITERATURE QC RATIONALE: {lit_rationale}

HYPOTHESIS TRACE (5-axis decomposition):
{trace_summary}

VALIDATION PLAN:
- primary_endpoint : {primary_endpoint}
- success_criteria : {success_criteria}
- failure_criteria : {failure_criteria}
- statistical_test : {statistical_test}

PROTOCOL HIGHLIGHTS (first 6 steps):
{protocol_summary}

Write a proposal narrative with these EXACT sections, in this order:
  1. Background        — 1-2 paragraphs framing the problem and what's known.
                         Be specific about prior work and remaining uncertainty.
  2. Hypothesis        — 1 short paragraph. State the falsifiable hypothesis
                         in declarative form, then list the falsifiability
                         conditions ("the hypothesis is supported iff …, refuted iff …").
  3. Mechanism         — 1-2 paragraphs explaining the proposed biological /
                         chemical / physical mechanism that connects intervention
                         to outcome. Cite mechanism literature where relevant.
  4. Approach          — 2 paragraphs walking through the experimental design at
                         a level a competent PhD could execute. Be specific about
                         model system, comparator, replicates, controls, readout.
  5. Expected Outcomes — 1 paragraph predicting magnitude AND direction, plus
                         what each outcome (positive / null / unexpected) implies
                         for the field.
  6. Limitations       — 1 paragraph honestly listing the design's weaknesses
                         (model-system limits, magnitude assumptions, alternative
                         explanations not ruled out, cost ceilings).
  7. Significance      — 1 paragraph: why this matters NOW, who benefits, what
                         door it opens for follow-up science.

Then write:
  - title    — one declarative sentence (≤ 120 chars), grant-ready
  - abstract — ≤ 250 words, MUST stand alone (no forward references)
  - conclusion — one paragraph that summarises what the team will know after
                 the experiment runs, regardless of outcome.

Return ONLY valid JSON:
{{
  "title": "...",
  "abstract": "...",
  "sections": [
    {{"heading": "Background", "body": "..."}},
    {{"heading": "Hypothesis", "body": "..."}},
    ...
  ],
  "conclusion": "..."
}}
"""


def _summarise_trace(trace: dict | None) -> str:
    if not trace:
        return "  (no trace generated)"
    lines = []
    for c in (trace.get("sub_claims") or []):
        axis = (c.get("axis") or "").upper()
        cert = c.get("certainty", "?")
        s = c.get("supports_count", 0)
        r = c.get("refutes_count", 0)
        lines.append(f"  - {axis}: {c.get('sub_claim','')[:160]} "
                     f"(certainty={cert}, supports={s}, refutes={r})")
    callout = trace.get("weakest_axis_callout", "")
    if callout:
        lines.append(f"  WEAKEST: {callout[:240]}")
    return "\n".join(lines) if lines else "  (no axes)"


def write_narrative(hypothesis: str, parsed: dict, literature_qc: dict,
                    hypothesis_trace: dict | None, protocol_steps: list[dict],
                    validation: dict) -> dict:
    proto_lines = []
    for s in protocol_steps[:6]:
        proto_lines.append(f"  Step {s.get('step','?')}. {s.get('title','')}: {s.get('description','')[:200]}")
    proto = "\n".join(proto_lines) if proto_lines else "  [no steps]"

    log("narrative", "writing PhD-style proposal narrative")

    result = chat_json(
        PROMPT.format(
            hypothesis=hypothesis,
            lit_signal=(literature_qc or {}).get("signal", "unknown"),
            lit_rationale=(literature_qc or {}).get("rationale", ""),
            trace_summary=_summarise_trace(hypothesis_trace),
            protocol_summary=proto,
            **{k: parsed.get(k, "unspecified") for k in
               ("intervention", "comparator", "model_system", "outcome_metric",
                "threshold", "mechanism", "domain")},
            **{k: validation.get(k, "unspecified") for k in
               ("primary_endpoint", "success_criteria", "failure_criteria",
                "statistical_test")},
        ),
        stage="narrative",
    )

    title = str(result.get("title", "")).strip()[:200]
    abstract = str(result.get("abstract", "")).strip()
    sections_raw = result.get("sections") or []
    sections: list[dict] = []
    seen = set()
    for s in sections_raw:
        if not isinstance(s, dict):
            continue
        heading = str(s.get("heading", "")).strip()
        body = str(s.get("body", "")).strip()
        if not heading or not body or heading in seen:
            continue
        seen.add(heading)
        sections.append({"heading": heading, "body": body})

    # Don't fabricate missing sections — but log when the LLM skipped one so the
    # caller can decide whether to retry.
    missing = [h for h in REQUIRED_SECTIONS if h not in seen]
    if missing:
        log("narrative", f"missing sections: {missing}")

    conclusion = str(result.get("conclusion", "")).strip()
    log("narrative", f"→ {len(sections)} sections, abstract={len(abstract)} chars")
    return {
        "title": title,
        "abstract": abstract,
        "sections": sections,
        "conclusion": conclusion,
    }
