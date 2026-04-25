"""
FEVER feature collection harness.

Loads a stratified sample of FEVER labelled_dev claims, runs the full
SourceChain pipeline on each, and writes per-claim features + gold labels
to reports/fever_features.json.

Features collected (for calibration fit + eval):
    p_sup, p_ref, p_nei   — authority-weighted NLI aggregate
    avg_authority         — mean source_authority across retrieved nodes
    num_sources           — number of retrieved (relevant) source nodes
    predicted_label       — uncalibrated pipeline output
    gold_label            — FEVER label in FEVER vocab

Run from backend/:
    .venv/Scripts/python.exe scripts/eval_fever.py --n 100
"""

import argparse
import asyncio
import json
import os
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Neutralize a stale HF token before importing datasets/sentence-transformers
os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")
for _k in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN", "HUGGINGFACE_HUB_TOKEN"):
    if os.environ.get(_k) == "":
        os.environ.pop(_k, None)

from dotenv import load_dotenv
load_dotenv()

from app.main import _run_pipeline  # noqa: E402
from app.pipeline.drift_scorer import aggregate_verdict  # noqa: E402


_FEVER_TO_OURS = {
    "SUPPORTS":        "SUPPORTED",
    "REFUTES":         "REFUTED",
    "NOT ENOUGH INFO": "NOT_ENOUGH_INFO",
}


def load_fever_stratified(n: int, seed: int = 42) -> list[dict]:
    """Load FEVER labelled_dev and return up to n claims stratified by label.
    Deduped by claim id."""
    from datasets import load_dataset
    print(f"Loading FEVER labelled_dev...")
    ds = load_dataset("fever", "v1.0", split="labelled_dev", trust_remote_code=True)

    by_label: dict[str, list[dict]] = defaultdict(list)
    seen_ids: set[int] = set()
    for row in ds:
        cid = row["id"]
        if cid in seen_ids:
            continue
        seen_ids.add(cid)
        label = row["label"]
        if label not in _FEVER_TO_OURS:
            continue
        by_label[label].append({
            "id": cid,
            "claim": row["claim"],
            "gold_label": _FEVER_TO_OURS[label],
        })

    rng = random.Random(seed)
    for label in by_label:
        rng.shuffle(by_label[label])

    per_class = n // 3
    out: list[dict] = []
    for label in ("SUPPORTS", "REFUTES", "NOT ENOUGH INFO"):
        out.extend(by_label[label][:per_class])
    rng.shuffle(out)
    return out[:n]


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=100, help="total claims (stratified across 3 classes)")
    parser.add_argument("--out", type=str, default="reports/fever_features.json")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    claims = load_fever_stratified(args.n, seed=args.seed)
    print(f"Selected {len(claims)} FEVER claims ({args.n // 3} per class).")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Resume support: load any existing progress.
    existing: list[dict] = []
    if out_path.exists():
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8")).get("results", [])
        except Exception:
            existing = []
    done_ids = {r["fever_id"] for r in existing if "fever_id" in r}
    print(f"Resuming: {len(done_ids)} claims already collected.")

    results = list(existing)
    t_start = time.time()

    for i, c in enumerate(claims, 1):
        if c["id"] in done_ids:
            continue
        print(f"\n[{i}/{len(claims)}] ({c['gold_label']}) {c['claim'][:80]}")
        t0 = time.time()
        try:
            graph = await _run_pipeline(c["claim"], quick=True)
            # Re-aggregate over the nodes to capture raw features regardless
            # of whether a calibration file was loaded at service start.
            raw_nodes = [n.model_dump() for n in graph.nodes]
            raw_agg = aggregate_verdict(raw_nodes) if raw_nodes else {
                "label": "REFUTED",
                "probs": {"SUPPORTED": 0.5, "REFUTED": 0.5},
                "confidence": 0.5,
                "features": {"p_sup": 0.0, "p_ref": 0.0, "p_nei": 1.0, "avg_authority": 0.0, "num_sources": 0},
            }
            row = {
                "fever_id":        c["id"],
                "claim":           c["claim"],
                "gold_label":      c["gold_label"],
                "predicted_label": raw_agg["label"],
                "pred_probs":      raw_agg["probs"],
                "features":        raw_agg["features"],
                "latency_s":       round(time.time() - t0, 2),
            }
            results.append(row)
            print(f"   pred={row['predicted_label']:15s} gold={row['gold_label']:15s} "
                  f"p_sup={row['features']['p_sup']:.2f} p_ref={row['features']['p_ref']:.2f} "
                  f"p_nei={row['features']['p_nei']:.2f}  ({row['latency_s']}s)")
        except Exception as e:
            print(f"   ERROR: {e}")
            results.append({"fever_id": c["id"], "claim": c["claim"], "error": str(e)})

        # Write incrementally so long runs can resume.
        out_path.write_text(
            json.dumps({
                "n_collected": len(results),
                "elapsed_s":   round(time.time() - t_start, 1),
                "results":     results,
            }, indent=2),
            encoding="utf-8",
        )

    n_valid = sum(1 for r in results if "error" not in r)
    n_correct = sum(1 for r in results if r.get("predicted_label") == r.get("gold_label"))
    print("\n" + "=" * 60)
    print(f"Collected features for {n_valid}/{len(results)} claims")
    print(f"Uncalibrated accuracy: {n_correct}/{n_valid} = {n_correct / max(n_valid, 1):.1%}")
    print(f"Features written to: {out_path}")
    print("\nNext: run scripts/fit_calibration.py to fit the calibration and compute ECE.")


if __name__ == "__main__":
    asyncio.run(main())
