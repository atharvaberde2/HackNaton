"""Study Design Synopsis — the page-1 PI-readable table real CRO proposals
always carry. Six rows + GLP statement + deliverables + acceptance criteria.

ONE LLM call. Returns a dict matching the StudyDesignSynopsis pydantic shape.
"""
from app.llm import chat_json
from app.logging_utils import log

PROMPT = """You are writing the Study Design Synopsis page-1 table for a contract research organisation (CRO) proposal. PIs scan this table BEFORE reading the protocol — make every value concrete and load-bearing.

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

VALIDATION PLAN ALREADY DRAFTED:
- primary_endpoint : {primary_endpoint}
- success_criteria : {success_criteria}
- failure_criteria : {failure_criteria}
- statistical_test : {statistical_test}
- sample_size_rationale : {sample_size_rationale}

PROTOCOL HIGHLIGHTS:
{protocol_summary}

Produce a Study Design Synopsis with these exact rows (every label below is required):
  - Test system        — exact line / strain / model with passage / age info
  - Group sizes        — n per group AND total animals/wells with rationale
  - Route / dose / freq — administration route, concentration / dose, frequency, duration
  - Endpoints          — primary endpoint + named secondary endpoints, each with the assay
  - Sacrifice schedule — for animal work; for in vitro studies use 'Time-course / readout schedule'
  - Deliverables       — concrete outputs the sponsor receives (raw data, QC report, etc.)

ALSO produce:
  - title              — one-line study title (≤ 120 chars, declarative)
  - glp_status         — choose: "non-GLP, exploratory" / "GLP-aligned" / "GLP" — match the rigour level
  - qa_clause          — one sentence: re-run policy if QC criteria are not met (real CROs always have this)
  - deliverables       — list of bullet strings (raw data, summary tables, methods doc, etc.)
  - acceptance_criteria — list of objective triggers that close the engagement
                         ("CV < 15% on positive control", "n>=6/group complete", "...")

Return ONLY valid JSON:
{{
  "title": "...",
  "rows": [
    {{"label": "Test system",        "value": "..."}},
    {{"label": "Group sizes",        "value": "..."}},
    {{"label": "Route / dose / freq", "value": "..."}},
    {{"label": "Endpoints",          "value": "..."}},
    {{"label": "Sacrifice schedule", "value": "..."}}
  ],
  "glp_status": "...",
  "qa_clause": "...",
  "deliverables": ["...", "..."],
  "acceptance_criteria": ["...", "..."]
}}
"""


def write_synopsis(hypothesis: str, parsed: dict, validation: dict,
                   protocol_steps: list[dict]) -> dict:
    log("synopsis", "writing study design synopsis")

    proto_lines = []
    for s in protocol_steps[:8]:
        proto_lines.append(f"  Step {s.get('step','?')}. {s.get('title','')}: {s.get('description','')[:160]}")
    protocol_summary = "\n".join(proto_lines) if proto_lines else "  [no protocol steps yet]"

    result = chat_json(
        PROMPT.format(
            hypothesis=hypothesis,
            protocol_summary=protocol_summary,
            **{k: parsed.get(k, "unspecified") for k in
               ("intervention", "comparator", "model_system", "outcome_metric",
                "threshold", "mechanism", "domain")},
            **{k: validation.get(k, "unspecified") for k in
               ("primary_endpoint", "success_criteria", "failure_criteria",
                "statistical_test", "sample_size_rationale")},
        ),
        stage="synopsis",
    )

    title = str(result.get("title", "")).strip()[:200]
    rows_raw = result.get("rows") or []
    rows = []
    for r in rows_raw:
        if not isinstance(r, dict):
            continue
        label = str(r.get("label", "")).strip()
        value = str(r.get("value", "")).strip()
        if label and value:
            rows.append({"label": label, "value": value})

    glp = str(result.get("glp_status", "non-GLP, exploratory")).strip() or "non-GLP, exploratory"
    qa = str(result.get("qa_clause", "")).strip()
    deliverables = [str(d).strip() for d in (result.get("deliverables") or []) if str(d).strip()]
    accept = [str(a).strip() for a in (result.get("acceptance_criteria") or []) if str(a).strip()]

    log("synopsis", f"→ rows={len(rows)} deliverables={len(deliverables)} accept={len(accept)}")
    return {
        "title": title,
        "rows": rows,
        "glp_status": glp,
        "qa_clause": qa,
        "deliverables": deliverables,
        "acceptance_criteria": accept,
    }
