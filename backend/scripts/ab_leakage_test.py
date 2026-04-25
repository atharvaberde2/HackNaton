"""
A/B leakage test: does the verdict LLM depend on retrieved evidence, or does it
answer from world knowledge?

Runs the full pipeline on N claims (condition A = with retrieved evidence),
then calls compute_verdict again with empty nodes/extracted_claims
(condition B = no evidence). Reports agreement rate.

If agreement > 90%, retrieval is theatre — the LLM produces the same verdict
either way, and the rest of the pipeline is decorative.

Run from backend/:
    .venv/Scripts/python.exe scripts/ab_leakage_test.py --n 20
"""

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
load_dotenv()

from app.main import _run_pipeline  # noqa: E402
from app.pipeline.verdict import compute_verdict  # noqa: E402


# Small mixed-difficulty test set: known true, known false, ambiguous.
# Labels are informational only; we're measuring agreement between conditions,
# not accuracy against ground truth.
TEST_CLAIMS = [
    ("The Great Wall of China is visible from the Moon with the naked eye.", "FALSE"),
    ("Water boils at 100 degrees Celsius at sea level.", "TRUE"),
    ("Humans only use 10 percent of their brains.", "FALSE"),
    ("The Eiffel Tower is located in Paris, France.", "TRUE"),
    ("Lightning never strikes the same place twice.", "FALSE"),
    ("The speed of light in a vacuum is approximately 299,792 kilometers per second.", "TRUE"),
    ("Bats are blind.", "FALSE"),
    ("The Amazon rainforest produces 20 percent of the world's oxygen.", "FALSE"),
    ("Mount Everest is the tallest mountain above sea level.", "TRUE"),
    ("Napoleon Bonaparte was extremely short for his time.", "FALSE"),
    ("DNA was discovered by Watson and Crick in 1953.", "MIXED"),
    ("Goldfish have a three-second memory.", "FALSE"),
    ("The Sahara is the largest desert in the world.", "FALSE"),
    ("Einstein failed math as a student.", "FALSE"),
    ("Coffee is made from roasted coffee beans.", "TRUE"),
    ("The Earth is approximately 4.5 billion years old.", "TRUE"),
    ("Vikings wore horned helmets in battle.", "FALSE"),
    ("The human body contains about 60 percent water.", "TRUE"),
    ("Sharks are mammals.", "FALSE"),
    ("The Pacific Ocean is the largest ocean on Earth.", "TRUE"),
]


async def run_one(claim_text: str) -> dict:
    """Returns {verdict_with_evidence, verdict_without_evidence, same, ...}."""
    # Condition A: full pipeline (real retrieval + evidence)
    t_a = time.time()
    graph = await _run_pipeline(claim_text, quick=True)
    a_verdict = graph.truth_verdict.verdict.value if graph.truth_verdict else "INSUFFICIENT_EVIDENCE"
    a_conf = graph.truth_verdict.confidence if graph.truth_verdict else 0.0
    a_time = time.time() - t_a

    # Condition B: same verdict LLM call, but with empty evidence
    t_b = time.time()
    b_result = await compute_verdict(claim_text, nodes=[], extracted_claims=[])
    b_verdict = b_result["verdict"]
    b_conf = b_result["confidence"]
    b_time = time.time() - t_b

    return {
        "claim": claim_text,
        "a_verdict": a_verdict,
        "a_confidence": a_conf,
        "a_time_s": round(a_time, 2),
        "b_verdict": b_verdict,
        "b_confidence": b_conf,
        "b_time_s": round(b_time, 2),
        "same_verdict": a_verdict == b_verdict,
    }


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=20, help="number of claims to test")
    parser.add_argument("--out", type=str, default="reports/ab_leakage_baseline.json")
    args = parser.parse_args()

    claims = TEST_CLAIMS[: args.n]
    print(f"Running A/B leakage test on {len(claims)} claims...")

    results = []
    for i, (claim, expected) in enumerate(claims, 1):
        print(f"\n[{i}/{len(claims)}] {claim[:70]}")
        try:
            r = await run_one(claim)
            r["expected_label"] = expected
            results.append(r)
            print(f"   A (with evidence):    {r['a_verdict']:25s} conf={r['a_confidence']:.2f}")
            print(f"   B (without evidence): {r['b_verdict']:25s} conf={r['b_confidence']:.2f}")
            print(f"   same={r['same_verdict']}")
        except Exception as e:
            print(f"   ERROR: {e}")
            results.append({"claim": claim, "error": str(e)})

    n_valid = sum(1 for r in results if "error" not in r)
    n_same = sum(1 for r in results if r.get("same_verdict"))
    agreement = n_same / n_valid if n_valid else 0.0

    summary = {
        "n_total": len(results),
        "n_valid": n_valid,
        "n_same_verdict": n_same,
        "agreement_rate": round(agreement, 3),
        "interpretation": (
            "LEAKAGE CONFIRMED — pipeline is theatre, LLM ignores retrieval"
            if agreement > 0.9
            else "Evidence meaningfully changes verdict — retrieval is load-bearing"
            if agreement < 0.6
            else "Partial leakage — evidence affects some verdicts but not most"
        ),
        "results": results,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n" + "=" * 60)
    print(f"Agreement rate: {agreement:.1%} ({n_same}/{n_valid})")
    print(f"Verdict: {summary['interpretation']}")
    print(f"Report saved to: {out_path}")


if __name__ == "__main__":
    asyncio.run(main())
