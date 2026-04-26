"""LLM evidence classifier. Given an axis sub-claim and N candidate paper
abstracts, return a per-candidate stance verdict with a verbatim quoted span.
"""
from app.llm import chat_json
from app.logging_utils import log

CLASSIFIER_PROMPT = """You are a strict scientific evidence classifier. Given ONE falsifiable sub-claim and a list of candidate papers (title + abstract), label each paper's stance toward the sub-claim AND extract a verbatim quote from its abstract that justifies your label.

SUB-CLAIM:
{sub_claim}

CANDIDATES:
{candidates}

For each candidate (by index), label one of:
  - "supports" — the paper provides evidence that the sub-claim is likely TRUE
  - "refutes"  — the paper provides evidence that the sub-claim is likely FALSE
  - "neutral"  — the paper is on-topic but doesn't directly bear on truth/falsity

Important rules:
  - The "quote" MUST be verbatim from the candidate's title or abstract — copy literally.
  - Keep quotes to one sentence (≤ 240 characters).
  - confidence ∈ [0.0, 1.0] is your strength of belief in the label.
  - If the abstract is empty / paywalled, label "neutral" with confidence 0.2 and an empty quote.

Return ONLY valid JSON:
{{
  "verdicts": [
    {{"idx": 0, "stance": "supports"|"refutes"|"neutral", "quote": "<verbatim>", "confidence": 0.0}}
  ]
}}
"""


def _format_candidates(candidates: list[dict]) -> str:
    lines = []
    for i, c in enumerate(candidates):
        title = (c.get("title") or "").strip()
        abstract = (c.get("abstract") or c.get("tldr") or "").strip()
        url = (c.get("url") or "").strip()
        year = c.get("year") or "n.d."
        lines.append(f"[{i}] ({year}) {title}")
        if url:
            lines.append(f"    URL: {url}")
        if abstract:
            lines.append(f"    ABSTRACT: {abstract[:600]}")
        lines.append("")
    return "\n".join(lines).strip()


def classify_evidence(sub_claim: str, candidates: list[dict]) -> list[dict]:
    """Returns list of {idx, stance, quote, confidence} aligned to candidates."""
    if not candidates:
        return []
    result = chat_json(
        CLASSIFIER_PROMPT.format(
            sub_claim=sub_claim,
            candidates=_format_candidates(candidates),
        ),
        stage="trace_classify",
    )
    verdicts = result.get("verdicts") or []
    out: list[dict] = []
    for v in verdicts:
        if not isinstance(v, dict):
            continue
        try:
            idx = int(v.get("idx", -1))
        except (TypeError, ValueError):
            continue
        if not (0 <= idx < len(candidates)):
            continue
        stance = str(v.get("stance", "neutral")).lower().strip()
        if stance not in {"supports", "refutes", "neutral"}:
            stance = "neutral"
        try:
            confidence = float(v.get("confidence", 0.5))
        except (TypeError, ValueError):
            confidence = 0.5
        confidence = max(0.0, min(1.0, confidence))
        quote = str(v.get("quote", "")).strip()[:240]
        out.append({
            "idx": idx,
            "stance": stance,
            "confidence": confidence,
            "quote": quote,
        })
    log("trace_classify", f"→ {len(out)} verdicts (sub_claim: {sub_claim[:60]!r})")
    return out
