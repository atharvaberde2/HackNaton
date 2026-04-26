"""Per-axis adversarial retrieval + classification.

For one axis sub-claim:
  1. Fan-out: OpenAlex + Semantic Scholar in parallel.
  2. Take top 8 candidates (deduped by title prefix).
  3. ONE LLM classifier call → per-candidate stance verdict + verbatim quote.
  4. Aggregate counts; pick top 3 evidence items (mix of stances).

Returns a dict matching the AxisClaim schema (without certainty/downgrade —
grade_scorer fills those).
"""
import asyncio
from typing import Any

from app.logging_utils import log
from app.pipeline.retrievers.scholarly_retriever import (
    _fetch_openalex,
    _fetch_semantic_scholar,
)
from app.pipeline.claim_tracing.evidence_classifier import classify_evidence


def _normalize_candidate(item: dict, source: str) -> dict:
    return {
        "title": (item.get("title") or "").strip(),
        "abstract": (item.get("abstract") or item.get("tldr") or item.get("content") or "")[:800],
        "url": item.get("url", ""),
        "year": item.get("year"),
        "source": source,
    }


def _dedupe(candidates: list[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for c in candidates:
        key = (c.get("title", "") or "").lower()[:80]
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(c)
    return out


async def trace_axis(axis: str, sub_claim: str, search_query: str) -> dict[str, Any]:
    log("trace_axis", f"axis={axis} q={search_query!r}")

    try:
        oa_result, s2_result = await asyncio.gather(
            _fetch_openalex(search_query),
            _fetch_semantic_scholar(search_query),
            return_exceptions=True,
        )
    except Exception as e:
        log("trace_axis", f"retrieval error {type(e).__name__}: {e}")
        oa_result, s2_result = [], []

    candidates: list[dict] = []
    if isinstance(oa_result, list):
        candidates.extend(_normalize_candidate(x, "openalex") for x in oa_result)
    if isinstance(s2_result, list):
        candidates.extend(_normalize_candidate(x, "semantic_scholar") for x in s2_result)

    candidates = _dedupe([c for c in candidates if (c.get("title") or "").strip()])[:8]

    if not candidates:
        return {
            "axis": axis,
            "sub_claim": sub_claim,
            "supports_count": 0,
            "refutes_count": 0,
            "neutral_count": 0,
            "top_evidence": [],
            "rationale": "No relevant literature surfaced for this axis.",
            "_n_candidates": 0,
        }

    # ONE LLM call for the whole batch.
    verdicts = await asyncio.to_thread(classify_evidence, sub_claim, candidates)

    supports = [v for v in verdicts if v["stance"] == "supports"]
    refutes  = [v for v in verdicts if v["stance"] == "refutes"]
    neutrals = [v for v in verdicts if v["stance"] == "neutral"]

    # top_evidence: prefer mixing stances. Take strongest refute, strongest support,
    # then next-strongest of either.
    def top(lst: list[dict]) -> list[dict]:
        return sorted(lst, key=lambda v: -v["confidence"])

    picks: list[dict] = []
    if refutes:
        picks.append(top(refutes)[0])
    if supports:
        picks.append(top(supports)[0])
    pool = top(refutes)[1:] + top(supports)[1:] + top(neutrals)
    for v in pool:
        if len(picks) >= 3:
            break
        if v not in picks:
            picks.append(v)

    top_evidence = []
    for v in picks[:3]:
        c = candidates[v["idx"]]
        top_evidence.append({
            "stance": v["stance"],
            "quote": v["quote"] or (c.get("abstract", "")[:200].strip()),
            "source_url": c.get("url", ""),
            "source_title": c.get("title", ""),
            "source_year": c.get("year"),
        })

    # Build a one-line rationale: prefer the highest-confidence refute if present.
    if refutes:
        r = top(refutes)[0]
        rationale = f"{len(refutes)} of {len(verdicts)} retrieved papers refute this sub-claim."
        if r["quote"]:
            rationale += f" Strongest: \"{r['quote'][:140]}…\"" if len(r["quote"]) > 140 else f" Strongest: \"{r['quote']}\""
    elif supports:
        rationale = f"{len(supports)} of {len(verdicts)} retrieved papers support this sub-claim."
    else:
        rationale = "Retrieved papers were on-topic but not directly informative."

    return {
        "axis": axis,
        "sub_claim": sub_claim,
        "supports_count": len(supports),
        "refutes_count": len(refutes),
        "neutral_count": len(neutrals),
        "top_evidence": top_evidence,
        "rationale": rationale,
        "_n_candidates": len(candidates),
    }
