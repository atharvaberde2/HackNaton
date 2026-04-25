"""Design the validation plan (success/failure criteria, controls, statistical test)."""
from app.llm import chat_json
from app.logging_utils import log
from app.pipeline.feedback_store import get_relevant_feedback, render_few_shot_block

VALIDATION_PROMPT = """You are designing the validation plan for a wet-lab experiment.

{feedback_block}PARSED HYPOTHESIS:
- intervention   : {intervention}
- comparator     : {comparator}
- model_system   : {model_system}
- outcome_metric : {outcome_metric}
- threshold      : {threshold}

ORIGINAL HYPOTHESIS:
{hypothesis}

Define how the experiment's success or failure will be judged.

Return ONLY valid JSON:
{{
  "primary_endpoint":      "<the single quantitative readout that decides the outcome>",
  "success_criteria":      "<concrete numeric pass condition tied to the threshold>",
  "failure_criteria":      "<concrete numeric fail condition>",
  "controls":              ["<negative control>", "<positive control>", "<other controls>"],
  "statistical_test":      "<the appropriate test, with which-tailed and significance level>",
  "sample_size_rationale": "<n per group + brief power-analysis-style justification>"
}}

Rules:
- Be specific. "Significant difference" is NOT acceptable — name the test (e.g. "two-tailed
  Welch's t-test, alpha=0.05") and the effect size you would consider meaningful.
- Sample size must be a number with a one-sentence justification (effect size, expected
  variance, prior literature norms for this assay type).
- Controls must include both a negative control AND, where applicable, a positive control.
"""


def design_validation(hypothesis: str, parsed: dict) -> dict:
    log("validation", "designing validation plan")
    feedback = get_relevant_feedback(parsed, "validation", limit=4)
    fb_block = render_few_shot_block(feedback)
    if fb_block:
        fb_block = fb_block + "\n"
    result = chat_json(
        VALIDATION_PROMPT.format(
            hypothesis=hypothesis,
            feedback_block=fb_block,
            intervention=parsed.get("intervention", "unspecified"),
            comparator=parsed.get("comparator", "unspecified"),
            model_system=parsed.get("model_system", "unspecified"),
            outcome_metric=parsed.get("outcome_metric", "unspecified"),
            threshold=parsed.get("threshold", "unspecified"),
        ),
        stage="validation",
    )

    out = {
        "primary_endpoint":      str(result.get("primary_endpoint", "")).strip(),
        "success_criteria":      str(result.get("success_criteria", "")).strip(),
        "failure_criteria":      str(result.get("failure_criteria", "")).strip(),
        "controls":              [str(c).strip() for c in (result.get("controls") or []) if str(c).strip()],
        "statistical_test":      str(result.get("statistical_test", "")).strip(),
        "sample_size_rationale": str(result.get("sample_size_rationale", "")).strip(),
    }
    log("validation", f"endpoint={out['primary_endpoint']!r}")
    return out
