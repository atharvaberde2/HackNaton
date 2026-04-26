"""GRADE-style certainty assignment for a single axis claim.

Pure heuristic, no LLM. Returns (certainty, downgrade_reasons).

Starting tier:
  - 'high'      if supports >= 3 and refutes == 0
  - 'moderate'  if supports >= 2
  - 'low'       if supports >= 1
  - 'very_low'  if supports == 0

Downgrades (cap at very_low):
  - heavy refutation (refutes >= 2)            → +1 'inconsistency: substantive refuting evidence'
  - small N (n_candidates < 5)                 → +1 'imprecision: few relevant papers'
  - single-source (top_evidence all same domain) → +1 'publication bias risk'
  - axis == 'specificity' AND no quoted span mentions the model_system → +1 'indirectness'
"""
from urllib.parse import urlparse

CERTAINTY_ORDER = ["very_low", "low", "moderate", "high"]


def _initial_tier(supports: int, refutes: int) -> str:
    if supports >= 3 and refutes == 0:
        return "high"
    if supports >= 2:
        return "moderate"
    if supports >= 1:
        return "low"
    return "very_low"


def _downgrade(tier: str, steps: int = 1) -> str:
    idx = CERTAINTY_ORDER.index(tier)
    return CERTAINTY_ORDER[max(0, idx - steps)]


def _domains_of(top_evidence: list[dict]) -> set[str]:
    domains: set[str] = set()
    for e in top_evidence:
        try:
            netloc = urlparse(e.get("source_url", "")).netloc
            if netloc:
                domains.add(netloc.replace("www.", ""))
        except Exception:
            continue
    return domains


def grade_certainty(axis_claim: dict, parsed: dict | None = None) -> tuple[str, list[str]]:
    supports = int(axis_claim.get("supports_count", 0) or 0)
    refutes  = int(axis_claim.get("refutes_count", 0) or 0)
    n_cand   = int(axis_claim.get("_n_candidates", 0) or 0)
    top_evidence = axis_claim.get("top_evidence", []) or []

    tier = _initial_tier(supports, refutes)
    reasons: list[str] = []

    if refutes >= 2:
        tier = _downgrade(tier, 1)
        reasons.append("inconsistency: substantive refuting evidence in the retrieved literature")

    if 0 < n_cand < 5:
        tier = _downgrade(tier, 1)
        reasons.append("imprecision: few relevant papers found for this axis")
    elif n_cand == 0:
        tier = "very_low"
        reasons.append("no evidence: the search returned no relevant literature")

    domains = _domains_of(top_evidence)
    if top_evidence and len(domains) == 1:
        tier = _downgrade(tier, 1)
        only = next(iter(domains))
        reasons.append(f"publication bias risk: all top evidence lives on a single domain ({only})")

    axis = axis_claim.get("axis")
    model_system = ((parsed or {}).get("model_system") or "").lower().strip()
    if axis == "specificity" and model_system:
        bag = " ".join((e.get("quote", "") or "") for e in top_evidence).lower()
        if model_system not in bag:
            tier = _downgrade(tier, 1)
            reasons.append(
                f"indirectness: no top evidence quote mentions the model system ({model_system})"
            )

    return tier, reasons
