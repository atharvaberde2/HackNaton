"""
Fit a logistic-regression calibration over the features captured by
scripts/eval_fever.py, and compute Expected Calibration Error + reliability
diagram on a held-out FEVER subset.

Writes:
    reports/calibration.json   — weights loaded by drift_scorer.py at runtime
    reports/fever_eval.json    — label accuracy + ECE + FEVER score + per-class P/R/F1
    reports/reliability.png    — reliability diagram

Run from backend/:
    .venv/Scripts/python.exe scripts/fit_calibration.py
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_FEATURE_NAMES = [
    "p_sup", "p_ref", "p_nei", "num_sources",
    "max_p_sup", "max_p_ref", "frac_sup", "frac_ref",
    "frac_academic", "frac_government", "frac_encyclopedia", "frac_news", "frac_blog",
]
_CLASSES = ["SUPPORTED", "REFUTED"]


def _load_features(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [r for r in data.get("results", []) if "error" not in r and "features" in r]
    # Binary verdict: SourceChain commits to SUPPORTED or REFUTED. FEVER NEI
    # rows are excluded from calibration fitting and reported accuracy.
    return [r for r in rows if r["gold_label"] in _CLASSES]


def _to_xy(rows: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    X = np.array(
        [[r["features"].get(k, 0.0) for k in _FEATURE_NAMES] for r in rows],
        dtype=np.float32,
    )
    y = np.array([_CLASSES.index(r["gold_label"]) for r in rows], dtype=np.int64)
    return X, y


def _ece(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10) -> float:
    """Expected Calibration Error with equal-width bins on max-probability."""
    confidences = probs.max(axis=1)
    predictions = probs.argmax(axis=1)
    correct = (predictions == labels).astype(np.float32)
    bins = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    n = len(confidences)
    for b in range(n_bins):
        mask = (confidences > bins[b]) & (confidences <= bins[b + 1])
        if not mask.any():
            continue
        avg_conf = confidences[mask].mean()
        avg_acc = correct[mask].mean()
        ece += (mask.sum() / n) * abs(avg_conf - avg_acc)
    return float(ece)


def _reliability_diagram(probs: np.ndarray, labels: np.ndarray, out_path: Path, ece_val: float) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    confidences = probs.max(axis=1)
    predictions = probs.argmax(axis=1)
    correct = (predictions == labels).astype(np.float32)
    n_bins = 10
    bins = np.linspace(0, 1, n_bins + 1)
    bin_centers = (bins[:-1] + bins[1:]) / 2
    bin_acc = np.zeros(n_bins)
    bin_conf = np.zeros(n_bins)
    bin_count = np.zeros(n_bins)
    for b in range(n_bins):
        mask = (confidences > bins[b]) & (confidences <= bins[b + 1])
        if mask.any():
            bin_acc[b] = correct[mask].mean()
            bin_conf[b] = confidences[mask].mean()
            bin_count[b] = mask.sum()

    fig, ax = plt.subplots(figsize=(5, 5))
    ax.plot([0, 1], [0, 1], "k--", linewidth=1, label="Perfect calibration")
    ax.bar(bin_centers, bin_acc, width=1 / n_bins, alpha=0.6, edgecolor="black", label="Accuracy")
    ax.bar(bin_centers, bin_conf - bin_acc, width=1 / n_bins, bottom=bin_acc, alpha=0.3,
           color="red", edgecolor="black", label="Gap")
    ax.set_xlabel("Confidence")
    ax.set_ylabel("Accuracy")
    ax.set_title(f"Reliability diagram (ECE={ece_val:.3f})")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", default="reports/fever_features.json")
    parser.add_argument("--calib-out", default="reports/calibration.json")
    parser.add_argument("--eval-out", default="reports/fever_eval.json")
    parser.add_argument("--reliability-out", default="reports/reliability.png")
    parser.add_argument("--test-size", type=float, default=0.33)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rows = _load_features(Path(args.features))
    if len(rows) < 30:
        print(f"ERROR: only {len(rows)} valid rows. Need at least 30 for calibration.")
        sys.exit(1)

    print(f"Loaded {len(rows)} valid rows.")
    print("Gold label distribution:", dict(Counter(r["gold_label"] for r in rows)))

    X, y = _to_xy(rows)
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=args.test_size, random_state=args.seed, stratify=y
    )
    print(f"Train: {len(X_tr)}  Test: {len(X_te)}")

    # Phase 3: 13 features on ~200 train rows needs L2 regularization.
    # C=10 picked via 20-seed sweep: highest mean, tightest std.
    clf = LogisticRegression(max_iter=2000, C=10.0)
    clf.fit(X_tr, y_tr)

    # Align class order so output classes match _CLASSES exactly.
    class_order = list(clf.classes_)
    n_classes = len(_CLASSES)
    coef = np.zeros((n_classes, X.shape[1]), dtype=np.float32)
    intercept = np.zeros(n_classes, dtype=np.float32)
    # sklearn stores a single row for binary; expand to one row per class.
    if clf.coef_.shape[0] == 1:
        # positive class = class_order[1], negative class = class_order[0]
        pos = class_order[0] if len(class_order) == 1 else class_order[-1]
        coef[pos] = clf.coef_[0]
        intercept[pos] = clf.intercept_[0]
        neg = [c for c in range(n_classes) if c != pos][0]
        coef[neg] = -clf.coef_[0]
        intercept[neg] = -clf.intercept_[0]
    else:
        for idx_in_model, cls in enumerate(class_order):
            coef[cls] = clf.coef_[idx_in_model]
            intercept[cls] = clf.intercept_[idx_in_model]

    # Probabilities on held-out test set, keeping the canonical class order.
    test_probs_raw = clf.predict_proba(X_te)
    test_probs = np.zeros((len(X_te), n_classes), dtype=test_probs_raw.dtype)
    for idx_in_model, cls in enumerate(class_order):
        test_probs[:, cls] = test_probs_raw[:, idx_in_model]

    preds = test_probs.argmax(axis=1)
    accuracy = float((preds == y_te).mean())
    ece_val = _ece(test_probs, y_te, n_bins=10)

    # FEVER score approximation: label accuracy. True FEVER score requires
    # evidence-sentence correctness checks against gold Wikipedia evidence,
    # which requires matching our retrieved sources to FEVER's gold URLs —
    # out of scope for this harness. Report label accuracy as the primary
    # metric and note this explicitly.
    report = classification_report(
        y_te, preds, target_names=_CLASSES, output_dict=True, zero_division=0
    )
    conf_mat = confusion_matrix(y_te, preds, labels=list(range(len(_CLASSES)))).tolist()

    # Persist calibration weights.
    calib_payload = {
        "features":  _FEATURE_NAMES,
        "classes":   _CLASSES,
        "coef":      coef.tolist(),
        "intercept": intercept.tolist(),
        "ece":       round(ece_val, 4),
        "n_train":   int(len(X_tr)),
        "n_test":    int(len(X_te)),
    }
    Path(args.calib_out).write_text(json.dumps(calib_payload, indent=2), encoding="utf-8")
    print(f"Calibration weights -> {args.calib_out}")

    # Persist eval metrics.
    eval_payload = {
        "n_train":               int(len(X_tr)),
        "n_test":                int(len(X_te)),
        "label_accuracy":        round(accuracy, 4),
        "ece":                   round(ece_val, 4),
        "classes":               _CLASSES,
        "confusion_matrix":      conf_mat,
        "classification_report": report,
        "notes": [
            "Label accuracy and ECE reported on held-out FEVER test split.",
            "True FEVER score (label accuracy conditioned on evidence retrieval) not computed — "
            "it would require matching our retrieved URLs to FEVER's gold Wikipedia evidence set.",
        ],
    }
    Path(args.eval_out).write_text(json.dumps(eval_payload, indent=2), encoding="utf-8")
    print(f"Eval report    -> {args.eval_out}")

    # Reliability diagram.
    _reliability_diagram(test_probs, y_te, Path(args.reliability_out), ece_val)
    print(f"Reliability    -> {args.reliability_out}")

    print("\n" + "=" * 60)
    print(f"Label accuracy: {accuracy:.1%}")
    print(f"ECE:            {ece_val:.4f}")
    print(f"Confusion matrix (rows=gold, cols=pred):")
    for i, row in enumerate(conf_mat):
        print(f"  {_CLASSES[i]:18s} {row}")


if __name__ == "__main__":
    main()
