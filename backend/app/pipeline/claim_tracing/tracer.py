"""Top-level entry: trace a hypothesis along 5 axes adversarially.

Returns a dict matching the HypothesisTrace pydantic shape — minus effect_size,
which is merged in by main.py from a separate effect_size_extractor.
"""
import asyncio
import time

from app.logging_utils import log
from app.pipeline.claim_tracing.hypothesis_decomposer import decompose_into_axes
from app.pipeline.claim_tracing.axis_tracer import trace_axis
from app.pipeline.claim_tracing.grade_scorer import grade_certainty, CERTAINTY_ORDER
from app.pipeline.claim_tracing.falsifiability_checker import check_falsifiability


async def trace_hypothesis(hypothesis: str, parsed: dict) -> dict:
    t0 = time.time()
    log("trace", f"━━━ trace_hypothesis start: {hypothesis[:80]!r}")

    axes_task = asyncio.create_task(decompose_into_axes(hypothesis, parsed))
    falsify_task = asyncio.create_task(asyncio.to_thread(check_falsifiability, hypothesis, parsed))
    axes = await axes_task

    if not axes:
        log("trace", "no axes decomposed — returning empty trace")
        falsify = await falsify_task
        return {
            "sub_claims": [],
            "weakest_axis": None,
            "weakest_axis_callout": "Hypothesis decomposition failed to produce axis sub-claims.",
            "overall_certainty": "very_low",
            "falsifiability": falsify,
            "effect_size": None,
        }

    log("trace", f"tracing {len(axes)} axes in parallel")
    axis_results = await asyncio.gather(
        *[trace_axis(a["axis"], a["sub_claim"], a["search_query"]) for a in axes],
        return_exceptions=True,
    )

    sub_claims: list[dict] = []
    for idx, r in enumerate(axis_results):
        if isinstance(r, Exception) or not isinstance(r, dict):
            log("trace", f"axis {axes[idx]['axis']} error: {r!r}")
            sub_claims.append({
                "axis": axes[idx]["axis"],
                "sub_claim": axes[idx]["sub_claim"],
                "certainty": "very_low",
                "supports_count": 0,
                "refutes_count": 0,
                "neutral_count": 0,
                "downgrade_reasons": ["retrieval/classification error"],
                "top_evidence": [],
                "rationale": "Evidence retrieval failed for this axis.",
            })
            continue
        certainty, downgrades = grade_certainty(r, parsed)
        sub_claims.append({
            "axis": r["axis"],
            "sub_claim": r["sub_claim"],
            "certainty": certainty,
            "supports_count": r["supports_count"],
            "refutes_count": r["refutes_count"],
            "neutral_count": r["neutral_count"],
            "downgrade_reasons": downgrades,
            "top_evidence": r["top_evidence"],
            "rationale": r["rationale"],
        })

    # Weakest axis: lowest certainty, tiebreak on most refutes_count.
    def weakness_key(c: dict) -> tuple[int, int]:
        cert = CERTAINTY_ORDER.index(c["certainty"]) if c["certainty"] in CERTAINTY_ORDER else 0
        return (cert, -c["refutes_count"])

    weakest = min(sub_claims, key=weakness_key)

    # weakest_axis_callout — the line the UI surfaces above everything else.
    callout_axis = weakest["axis"].replace("_", " ").title().replace("Operationalization", "Operationalization")
    detail = ""
    refute_evidence = [e for e in weakest["top_evidence"] if e.get("stance") == "refutes"]
    if refute_evidence:
        q = refute_evidence[0].get("quote", "").strip()
        n = weakest["refutes_count"]
        detail = f"{n} source{'s' if n != 1 else ''} refute this. \"{q}\"" if q else f"{n} sources refute this."
    elif weakest["certainty"] in ("very_low", "low"):
        detail = weakest["rationale"]
    else:
        detail = weakest["rationale"]
    weakest_axis_callout = f"Weakest axis — {callout_axis}: {detail}"

    overall = min(sub_claims, key=lambda c: CERTAINTY_ORDER.index(c["certainty"]))["certainty"]

    falsify = await falsify_task

    elapsed = time.time() - t0
    log("trace", f"━━━ done in {elapsed:.1f}s | weakest={weakest['axis']} overall={overall}")

    return {
        "sub_claims": sub_claims,
        "weakest_axis": weakest["axis"],
        "weakest_axis_callout": weakest_axis_callout,
        "overall_certainty": overall,
        "falsifiability": falsify,
        "effect_size": None,
    }
