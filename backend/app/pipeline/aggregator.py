"""
Final confidence aggregation.

The LLM verdict is final. Two validators can only REDUCE confidence:
  1. Authority vote: if weighted chunk authority strongly disagrees with the LLM.
  2. Retrieval asymmetry: if one side came back near-empty.
Neither validator can flip the verdict direction.
"""


def compute_authority_verdict(supporting: list[dict], refuting: list[dict]) -> tuple[str, float]:
    """Authority-weighted vote as a single validator signal."""
    S = sum(c.get("weight", 0.0) for c in supporting)
    R = sum(c.get("weight", 0.0) for c in refuting)
    if S + R == 0:
        return "UNCERTAIN", 0.5
    p_sup = S / (S + R)
    if p_sup > 0.55:
        return "SUPPORTED", p_sup
    if p_sup < 0.45:
        return "REFUTED", 1 - p_sup
    return "UNCERTAIN", 0.5


def authority_penalty(llm_verdict: str, auth_verdict: str, auth_confidence: float) -> float:
    """Reduce confidence if authority strongly disagrees with the LLM."""
    if auth_verdict == "UNCERTAIN":
        return 1.0
    if auth_verdict != llm_verdict and auth_confidence > 0.65:
        return 0.80
    return 1.0


def asymmetry_penalty(sup_yield: int, ref_yield: int, max_yield: int = 6) -> float:
    """One side near-empty = verdict wasn't stress-tested."""
    balance = min(sup_yield, ref_yield) / max_yield
    if balance >= 0.5:
        return 1.0
    if balance >= 0.2:
        return 0.85
    return 0.70


def aggregate_sub_claim(
    sub_claim: str,
    llm_result: dict,
    supporting: list[dict],
    refuting: list[dict],
    sch_sup: int,
    sch_ref: int,
) -> dict:
    final_verdict   = llm_result["verdict"]
    base_confidence = llm_result["confidence"]

    auth_verdict, auth_conf = compute_authority_verdict(supporting, refuting)
    pen_auth = authority_penalty(final_verdict, auth_verdict, auth_conf)
    pen_asym = asymmetry_penalty(sch_sup, sch_ref)

    confidence = base_confidence * pen_auth * pen_asym
    confidence = max(0.50, min(0.98, confidence))

    return {
        "sub_claim":          sub_claim,
        "verdict":            final_verdict,
        "confidence":         round(confidence, 3),
        "reasoning":          llm_result.get("reasoning", ""),
        "stronger_side":      llm_result.get("stronger_side", "EQUAL"),
        "llm_confidence":     round(base_confidence, 3),
        "auth_verdict":       auth_verdict,
        "auth_confidence":    round(auth_conf, 3),
        "penalty_auth":       pen_auth,
        "penalty_asymmetry":  pen_asym,
        "supporting_chunks":  supporting,
        "refuting_chunks":    refuting,
        "scholarly_sup_yield": sch_sup,
        "scholarly_ref_yield": sch_ref,
    }


def aggregate_overall(results: list[dict]) -> tuple[str, float]:
    """
    Conjunctive logic across sub-claims.
    Any confidently-REFUTED sub-claim drags the whole claim to REFUTED.
    """
    if not results:
        return "UNCERTAIN", 0.5
    for r in results:
        if r["verdict"] == "REFUTED" and r["confidence"] > 0.6:
            return "REFUTED", r["confidence"]
    if all(r["verdict"] == "SUPPORTED" for r in results):
        return "SUPPORTED", min(r["confidence"] for r in results)
    return "REFUTED", 0.55
