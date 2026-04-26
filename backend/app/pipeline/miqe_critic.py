"""MIQE / ARRIVE / MIAME / STAR compliance critique.

ONE LLM call. Picks the most relevant standard for the experiment's domain,
runs a checklist, returns a ComplianceBadge dict with score/total/items.

Standards covered:
  - MIQE   — RT-qPCR experiments
  - ARRIVE — animal research reporting
  - MIAME  — microarray / transcriptomics
  - STAR   — Cell-press structured reporting (general molecular biology)
  - general — fallback rigour checklist
"""
from app.llm import chat_json
from app.logging_utils import log

STANDARDS_HINT = {
    "ARRIVE": "in vivo / animal research (mice, rats, zebrafish, etc.)",
    "MIQE":   "RT-qPCR / real-time PCR / digital PCR",
    "MIAME":  "microarray / transcriptomics / RNA-seq array",
    "STAR":   "Cell-press structured molecular biology reporting",
    "general": "any experiment without a more specific standard",
}

PROMPT = """You are auditing an experimental plan against a reporting standard. Pick the SINGLE most appropriate standard for this experiment, then run a tight checklist.

PARSED HYPOTHESIS:
- intervention   : {intervention}
- model_system   : {model_system}
- outcome_metric : {outcome_metric}
- domain         : {domain}

PROTOCOL HIGHLIGHTS:
{protocol_summary}

VALIDATION:
- primary_endpoint : {primary_endpoint}
- statistical_test : {statistical_test}
- sample_size_rationale : {sample_size_rationale}
- controls         : {controls}

Pick `primary_standard` from this exact set: ["MIQE", "ARRIVE", "MIAME", "STAR", "general"].
Apply these rules:
  - in vivo with animals → ARRIVE
  - RT-qPCR / digital PCR mentioned → MIQE
  - microarray / RNA-seq mentioned → MIAME
  - molecular biology / biochemistry without one of the above → STAR
  - else → general

Then list 6–10 checklist items relevant to that standard, marking each `satisfied: true` or
`satisfied: false` based ONLY on what is visible in the hypothesis / protocol / validation
above. For each item set a 1-sentence `note`. Be strict — if the plan does not explicitly
state something, mark it not satisfied.

Return ONLY valid JSON:
{{
  "primary_standard": "MIQE",
  "items": [
    {{"item": "Sample acquisition and handling described", "satisfied": true,  "note": "..."}},
    {{"item": "Reverse transcription details documented", "satisfied": false, "note": "..."}}
  ],
  "summary": "<one sentence overall>"
}}
"""

VALID_STANDARDS = {"MIQE", "ARRIVE", "MIAME", "STAR", "general"}


def critique_compliance(parsed: dict, protocol_steps: list[dict], validation: dict) -> dict:
    proto_lines = []
    for s in protocol_steps[:8]:
        proto_lines.append(f"  Step {s.get('step','?')}. {s.get('title','')}: {s.get('description','')[:160]}")
    proto = "\n".join(proto_lines) if proto_lines else "  [no steps]"

    log("miqe", "running compliance critique")
    result = chat_json(
        PROMPT.format(
            protocol_summary=proto,
            controls=", ".join(validation.get("controls") or []) or "(none specified)",
            **{k: parsed.get(k, "unspecified") for k in
               ("intervention", "model_system", "outcome_metric", "domain")},
            **{k: validation.get(k, "unspecified") for k in
               ("primary_endpoint", "statistical_test", "sample_size_rationale")},
        ),
        stage="miqe",
    )

    standard = str(result.get("primary_standard", "general")).strip()
    if standard not in VALID_STANDARDS:
        standard = "general"

    items_raw = result.get("items") or []
    items: list[dict] = []
    for it in items_raw:
        if not isinstance(it, dict):
            continue
        text = str(it.get("item", "")).strip()
        if not text:
            continue
        items.append({
            "standard": standard,
            "item": text,
            "satisfied": bool(it.get("satisfied", False)),
            "note": str(it.get("note", "")).strip(),
        })

    score = sum(1 for it in items if it["satisfied"])
    total = len(items)
    summary = str(result.get("summary", "")).strip()

    log("miqe", f"→ standard={standard} score={score}/{total}")
    return {
        "primary_standard": standard,
        "score": score,
        "total": total,
        "items": items,
        "summary": summary,
    }
