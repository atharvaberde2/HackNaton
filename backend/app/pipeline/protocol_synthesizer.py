"""Generate a step-by-step protocol grounded in real published methodology.

Pulls candidate protocols from protocols.io / bio-protocol / Nature Protocols /
JOVE / OpenWetWare via Exa, then has the LLM synthesize a methodology that cites
these references inline.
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
- A reference is "relevant" if it covers the same intervention class (e.g. "trehalose
  cryopreservation"), or the same model system, or the same readout — not just a vague
  topical match. Surface-level topical match counts.
- If at least one reference is relevant, you MUST list its index in `grounded_refs` AND
  reference it inline in the description like "(ref 2)" or "(refs 1, 3)".
- If literally none of the references are relevant to a step (e.g. a generic centrifugation
  step), leave `grounded_refs` empty. Do NOT fabricate citations.
- At the end, AT LEAST half of the steps should have at least one ref unless the references
  truly do not cover this experiment type.

Write a complete protocol the lab can follow. Be specific:
- Real concentrations (e.g. "10% w/v trehalose in 90% FBS / 5% DMSO"), volumes, temperatures, incubation times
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
      "grounded_refs": [<reference indices cited in this step's description>]
    }}
  ]
}}

Aim for 6-12 steps. The first step should be preparation/setup; the last should be readout/measurement.
"""


def _format_refs(refs: list[dict]) -> str:
    if not refs:
        return "  [No published protocol references retrieved — write a generic methodology and leave grounded_refs empty.]"
    return "\n".join(
        f"  [{i+1}] {r['source']}: {r['title']}\n"
        f"      URL: {r['url']}\n"
        f"      EXCERPT: {r['snippet'][:300]}"
        for i, r in enumerate(refs)
    )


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
        grounded_idxs = []
        for r in (s.get("grounded_refs") or []):
            try:
                ri = int(r)
                if 1 <= ri <= len(refs):
                    grounded_idxs.append(ri)
            except (TypeError, ValueError):
                continue
        steps.append({
            "step": int(s.get("step", i)),
            "title": str(s.get("title", "")).strip() or f"Step {i}",
            "description": str(s.get("description", "")).strip(),
            "duration_minutes": s.get("duration_minutes") if isinstance(s.get("duration_minutes"), int) else None,
            "critical_parameters": [str(p) for p in (s.get("critical_parameters") or []) if str(p).strip()],
            "grounded_refs": grounded_idxs,
        })

    log("protocol", f"→ {len(steps)} steps | {sum(1 for s in steps if s['grounded_refs'])} cite a real ref")
    return {"steps": steps, "references": refs}
