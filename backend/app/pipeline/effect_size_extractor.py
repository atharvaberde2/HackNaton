"""Effect-size distribution extractor.

Reads the literature-QC candidate references' titles + abstracts (and any
hypothesis-trace evidence quotes), asks an LLM to extract numeric reported
effect sizes for the user's outcome metric, and produces a histogram with the
user's predicted threshold marked.

Honest framing: this is "reported effect-size distribution," not
"meta-analysis." Extraction confidence is reported per-paper.
"""
import re
from statistics import median

from app.llm import chat_json
from app.logging_utils import log

PROMPT = """You are extracting REPORTED effect sizes from research-paper abstracts so we can show the user where their predicted effect size sits in the published distribution.

USER'S OUTCOME METRIC: {outcome_metric}
USER'S PREDICTED THRESHOLD: {threshold}

CANDIDATE PAPERS (title + abstract):
{candidates}

For each paper that reports a numeric effect size COMPARABLE to the user's metric, extract:
  - idx          : the candidate index
  - reported     : the numeric value (just the number — no units)
  - unit         : the unit, if visible ("pp", "%", "fold", etc.) — must match what the user's threshold uses where possible
  - direction    : "increase" | "decrease" | "neutral"
  - confidence   : "high" | "medium" | "low" — how confidently you could read it from the abstract

Skip papers that don't report a numeric effect comparable to the user's metric.

Also produce:
  - inferred_unit  : the canonical unit you used to normalise (the user's threshold's unit, e.g. "pp")
  - notes          : 1–2 short sentences on what kinds of values you accepted/rejected

Return ONLY valid JSON:
{{
  "inferred_unit": "...",
  "notes": "...",
  "extractions": [
    {{"idx": 0, "reported": 12.5, "unit": "pp", "direction": "increase", "confidence": "high"}}
  ]
}}
"""

_NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")


def _parse_user_threshold(threshold: str) -> float | None:
    if not threshold:
        return None
    m = _NUMBER_RE.search(threshold)
    if not m:
        return None
    try:
        return float(m.group(0))
    except ValueError:
        return None


def _bucket(values: list[float]) -> list[dict]:
    """Bin into ~5 evenly-spaced buckets across the observed range."""
    if not values:
        return []
    lo = min(values)
    hi = max(values)
    if hi - lo < 1e-9:
        return [{"label": f"{lo:g}", "count": len(values), "examples": []}]
    n_bins = min(5, max(3, len(values) // 2 or 3))
    width = (hi - lo) / n_bins
    bins: list[dict] = []
    for i in range(n_bins):
        b_lo = lo + i * width
        b_hi = lo + (i + 1) * width
        label = f"{b_lo:.1f}–{b_hi:.1f}"
        count = sum(1 for v in values if (b_lo <= v < b_hi) or (i == n_bins - 1 and v <= b_hi))
        bins.append({"label": label, "count": count, "examples": []})
    return bins


def _percentile(value: float, sample: list[float]) -> float:
    if not sample:
        return 0.0
    below = sum(1 for v in sample if v <= value)
    return round(100.0 * below / len(sample), 1)


def extract_effect_sizes(parsed: dict, qc_candidates: list[dict],
                         trace_evidence: list[dict] | None = None) -> dict | None:
    """qc_candidates: list of {title, abstract, url, year} (Lit QC's input candidates).
    trace_evidence: optional flat list of {quote, source_url, source_title} from
    hypothesis trace's top_evidence; used as additional context.
    Returns an EffectSizeHistogram-shaped dict, or None if nothing could be extracted."""
    metric = parsed.get("outcome_metric") or "primary outcome"
    threshold = parsed.get("threshold") or ""
    user_value = _parse_user_threshold(threshold)

    if not qc_candidates:
        return None

    pool = qc_candidates[:10]
    listing_lines = []
    for i, c in enumerate(pool):
        title = (c.get("title") or "").strip()
        abstract = (c.get("abstract") or c.get("tldr") or "")[:600].strip()
        listing_lines.append(f"[{i}] ({c.get('year','n.d.')}) {title}\n    {abstract}")
    if trace_evidence:
        for e in trace_evidence[:6]:
            q = (e.get("quote") or "").strip()
            if q:
                listing_lines.append(f"[trace] {q}")

    listing = "\n\n".join(listing_lines)

    result = chat_json(
        PROMPT.format(
            outcome_metric=metric,
            threshold=threshold or "(not specified)",
            candidates=listing,
        ),
        stage="effect_size",
    )

    extractions_raw = result.get("extractions") or []
    rows: list[tuple[float, str, dict]] = []
    confidence_counts = {"high": 0, "medium": 0, "low": 0}

    for ex in extractions_raw:
        if not isinstance(ex, dict):
            continue
        try:
            idx = int(ex.get("idx", -1))
            val = float(ex.get("reported"))
        except (TypeError, ValueError):
            continue
        conf = str(ex.get("confidence", "medium")).lower().strip()
        if conf not in confidence_counts:
            conf = "medium"
        confidence_counts[conf] += 1
        if 0 <= idx < len(pool):
            cand = pool[idx]
        else:
            cand = {"title": "(trace evidence)", "year": None}
        rows.append((val, conf, cand))

    if not rows:
        log("effect_size", "no numeric effect sizes extracted")
        return None

    values = [v for v, _, _ in rows]
    median_val = median(values)
    user_pct = _percentile(user_value, values) if user_value is not None else None
    bins = _bucket(values)

    # Attach a few example citations to the bins
    if bins:
        for v, _, cand in rows:
            label = cand.get("title", "")[:80]
            year = cand.get("year")
            example = f"{label} ({year})" if year else label
            for b in bins:
                if "–" not in b["label"]:
                    continue
                lo_str, hi_str = b["label"].split("–")
                try:
                    lo_v = float(lo_str)
                    hi_v = float(hi_str)
                except ValueError:
                    continue
                if lo_v <= v <= hi_v:
                    if len(b["examples"]) < 3 and example not in b["examples"]:
                        b["examples"].append(example)
                    break

    overall_conf = max(confidence_counts, key=confidence_counts.get)
    inferred_unit = str(result.get("inferred_unit", "")).strip()
    if not inferred_unit:
        # Fallback: pull a unit hint from the user's threshold
        m = re.search(r"(pp|percentage points|%|fold|x|×|mg/L|µM|nM)", threshold, re.I)
        inferred_unit = m.group(0) if m else "(unitless)"

    metric_label = f"{metric} ({inferred_unit})"

    log("effect_size", f"→ n={len(rows)} median={median_val:.2f} user_pct={user_pct}")
    return {
        "metric": metric_label,
        "user_predicted_value": user_value,
        "user_percentile": user_pct,
        "bins": bins,
        "median_reported": round(median_val, 2),
        "n_papers": len(rows),
        "extraction_confidence": overall_conf,
    }
