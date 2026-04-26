"""Falsifiability pre-check.

ONE LLM call. Asks: is this hypothesis falsifiable? Are the threshold,
comparator, and outcome operationalised? Returns a FalsifiabilityResult dict.
"""
import re

from app.llm import chat_json
from app.logging_utils import log

PROMPT = """You are a strict reviewer checking whether a scientific hypothesis is *falsifiable as written*. A hypothesis is falsifiable when:
  - the threshold is a concrete number with a unit (or a clear categorical cutoff),
  - the comparator is a real, current standard of practice (not 'untreated' alone, not strawman),
  - the outcome metric is measurable in this experiment with one accepted assay.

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

Return ONLY valid JSON in this shape:
{{
  "is_falsifiable": true|false,
  "threshold_operationalized": true|false,
  "comparator_realistic": true|false,
  "outcome_measurable": true|false,
  "issues": ["<short bullet>", "..."],
  "suggestion": "<single-sentence rewrite that addresses the most important issue, or empty string if none>"
}}
"""

_NUMBER_UNIT_RE = re.compile(
    r"\d+(?:\.\d+)?\s*(?:%|percentage point|pp|fold|x|×|mg/L|µg|ug|ng|µM|uM|nM|mmol|µmol|mL|min|hr|hour|day|week|°C|nm|kDa|copies|cfu|cells)",
    re.I,
)


def _heuristic_threshold_ok(threshold: str) -> bool:
    if not threshold or threshold.lower() == "unspecified":
        return False
    return bool(_NUMBER_UNIT_RE.search(threshold))


def check_falsifiability(hypothesis: str, parsed: dict) -> dict:
    log("trace_falsify", "running falsifiability check")

    result = chat_json(
        PROMPT.format(
            hypothesis=hypothesis,
            **{k: parsed.get(k, "unspecified") for k in
               ("intervention", "comparator", "model_system", "outcome_metric",
                "threshold", "mechanism", "domain")},
        ),
        stage="trace_falsify",
    )

    threshold_op = bool(result.get("threshold_operationalized"))
    if not threshold_op and _heuristic_threshold_ok(parsed.get("threshold", "")):
        threshold_op = True
    comparator_ok = bool(result.get("comparator_realistic", False))
    outcome_ok    = bool(result.get("outcome_measurable", False))
    is_falsifiable = bool(result.get("is_falsifiable",
                                     threshold_op and comparator_ok and outcome_ok))

    issues_raw = result.get("issues") or []
    issues = [str(x).strip() for x in issues_raw if str(x).strip()][:6]
    suggestion = str(result.get("suggestion", "")).strip()

    out = {
        "is_falsifiable": is_falsifiable,
        "threshold_operationalized": threshold_op,
        "comparator_realistic": comparator_ok,
        "outcome_measurable": outcome_ok,
        "issues": issues,
        "suggestion": suggestion,
    }
    log("trace_falsify", f"→ falsifiable={is_falsifiable} issues={len(issues)}")
    return out
