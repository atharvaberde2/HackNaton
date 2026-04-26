"""Decompose a hypothesis into 5 falsifiable axis sub-claims.

Axes:
  - mechanism:        does the proposed pathway work?
  - magnitude:        is the predicted effect size in the published distribution?
  - specificity:      does the model system actually support this?
                      (e.g. trehalose is non-permeating in mammalian cells —
                       so 'membrane stabilization' fails before benchwork starts)
  - comparator:       is the baseline a real standard of practice?
  - operationalization: is the outcome measurable with one accepted assay?

For each axis, we also produce a punchy `search_query` that the axis tracer
uses to retrieve adversarial evidence.
"""
from app.llm import chat_json
from app.logging_utils import log

DECOMPOSE_PROMPT = """You are a senior peer reviewer decomposing a scientific hypothesis into FIVE falsifiable sub-claims along these axes. Your goal is to surface hypothesis-killers BEFORE bench time — especially mechanism / specificity gaps the proposing scientist may have missed.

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

For EACH of the five axes, write:
  - sub_claim     : a single declarative falsifiable sentence whose truth value
                    determines whether the overall hypothesis can possibly succeed
  - search_query  : a 4–10 word query string optimised for OpenAlex / Semantic Scholar
                    that will retrieve papers most likely to SUPPORT or REFUTE the sub_claim

AXIS DEFINITIONS — read carefully:

1. mechanism: Does the proposed mechanism produce the predicted effect *in principle*?
   Example for trehalose cryopreservation: "Trehalose stabilises lipid bilayers at low temperatures via hydroxyl-mediated water replacement."

2. magnitude: Is the predicted effect size in the range of what's been reported?
   Example: "Cryoprotectant substitutions reporting >10pp post-thaw viability gains in mammalian cells exist in the published record."

3. specificity: Can the intervention physically reach the proposed mechanism's site of action in this exact model system? This axis catches: non-permeating molecules, model-system incompatibility, missing receptors, irrelevant developmental stages.
   Example for trehalose in HeLa: "Trehalose is membrane-permeating in mammalian HeLa cells without electroporation, microinjection, or a TRET1 transgene."
   This axis is the most important for catching killers — be aggressive.

4. comparator: Is the named baseline a real, current standard of practice (not strawman)?
   Example: "10% DMSO in FBS is the canonical mammalian cryopreservation standard cited in current protocols."

5. operationalization: Is the outcome measurable in this experiment with a single accepted assay, with a defined success threshold?
   Example: "Post-thaw viability is routinely measured by trypan blue exclusion or PI flow cytometry with reproducible cutoffs."

Return ONLY valid JSON in this shape:
{{
  "axes": [
    {{"axis": "mechanism",         "sub_claim": "...", "search_query": "..."}},
    {{"axis": "magnitude",         "sub_claim": "...", "search_query": "..."}},
    {{"axis": "specificity",       "sub_claim": "...", "search_query": "..."}},
    {{"axis": "comparator",        "sub_claim": "...", "search_query": "..."}},
    {{"axis": "operationalization","sub_claim": "...", "search_query": "..."}}
  ]
}}
"""

VALID_AXES = ("mechanism", "magnitude", "specificity", "comparator", "operationalization")


async def decompose_into_axes(hypothesis: str, parsed: dict) -> list[dict]:
    log("trace_decompose", f"decomposing: {hypothesis[:100]!r}")
    result = chat_json(
        DECOMPOSE_PROMPT.format(
            hypothesis=hypothesis,
            **{k: parsed.get(k, "unspecified") for k in
               ("intervention", "comparator", "model_system", "outcome_metric",
                "threshold", "mechanism", "domain")},
        ),
        stage="trace_decompose",
    )
    raw_axes = result.get("axes") or []
    out: list[dict] = []
    seen = set()
    for a in raw_axes:
        if not isinstance(a, dict):
            continue
        axis = str(a.get("axis", "")).strip().lower()
        if axis not in VALID_AXES or axis in seen:
            continue
        sub_claim = str(a.get("sub_claim", "")).strip()
        search_query = str(a.get("search_query", "")).strip() or sub_claim
        if not sub_claim:
            continue
        out.append({"axis": axis, "sub_claim": sub_claim, "search_query": search_query})
        seen.add(axis)

    # Ensure ordering for downstream UI
    out.sort(key=lambda d: VALID_AXES.index(d["axis"]))
    log("trace_decompose", f"→ {len(out)} axes decomposed")
    return out
