"""Parse a free-text scientific hypothesis into structured fields that drive
every downstream planning step (protocol, materials, validation)."""
from app.llm import chat_json
from app.logging_utils import log

PARSE_PROMPT = """You are parsing a scientific hypothesis into structured fields.

A strong hypothesis names a specific intervention, a measurable outcome with a threshold,
a mechanistic reason, and a clear control. Extract these even if they are implicit.

HYPOTHESIS:
{hypothesis}

Return ONLY valid JSON with these exact keys:
{{
  "intervention": "<what is being applied or changed>",
  "comparator": "<the control or baseline being compared against>",
  "outcome_metric": "<what is measured, including units when stated>",
  "threshold": "<the success threshold — be specific (e.g. '>=15 percentage points')>",
  "model_system": "<cells, mice strain, sample type, biosensor format, etc.>",
  "mechanism": "<the hypothesized biological/chemical/physical mechanism>",
  "domain": "<one of: diagnostics | cell_biology | microbiology | gut_health | climate | materials | other>"
}}

Rules:
- If a field is genuinely absent, write "unspecified" — never invent.
- Keep each field to one clause; do NOT restate the entire hypothesis.
- For comparator: if not stated, infer the obvious control (e.g. standard protocol, untreated, vehicle).
"""


def parse_hypothesis(hypothesis: str) -> dict:
    log("parse", f"hypothesis: {hypothesis!r}")
    result = chat_json(PARSE_PROMPT.format(hypothesis=hypothesis), stage="parse")

    fields = ["intervention", "comparator", "outcome_metric", "threshold",
              "model_system", "mechanism", "domain"]
    for f in fields:
        result.setdefault(f, "unspecified")

    log("parse", f"intervention={result['intervention']!r}")
    log("parse", f"outcome={result['outcome_metric']!r} threshold={result['threshold']!r}")
    log("parse", f"domain={result['domain']!r}")
    return result
