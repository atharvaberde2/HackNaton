"""Literature Quality Control: novelty signal + 1-3 closest references.

Reuses the existing scholarly retriever's per-source helpers. The novelty signal
is decided by an LLM that compares the hypothesis to retrieved titles+abstracts.
"""
import asyncio

from app.llm import chat_json
from app.logging_utils import log
from app.pipeline.retrievers.scholarly_retriever import (
    _fetch_openalex,
    _fetch_semantic_scholar,
    _fetch_pubmed,
    is_health_claim,
)

NOVELTY_PROMPT = """You are doing a quick novelty check for a scientific hypothesis.
This is NOT a full literature review — it is a fast signal.

HYPOTHESIS:
{hypothesis}

CANDIDATE PAPERS (title + abstract snippet):
{candidates}

Decide ONE label and pick at most 3 references that justify it.

Labels:
- "exact_match_found"   : a paper tests essentially the same intervention, model, and outcome
- "similar_work_exists" : related work exists but a meaningful variable differs
                          (different model system, intervention, threshold, or comparator)
- "not_found"           : no candidate paper actually tests this hypothesis

Return ONLY valid JSON:
{{
  "signal": "exact_match_found" | "similar_work_exists" | "not_found",
  "rationale": "<one sentence — name what overlaps or what is new>",
  "selected_indices": [<integers from the candidate list, at most 3>],
  "similarity_notes": {{ "<index>": "<why this paper is relevant>" }}
}}
"""


def _build_query(parsed: dict) -> str:
    parts = [parsed.get("intervention", ""), parsed.get("model_system", ""),
             parsed.get("outcome_metric", "")]
    return " ".join(p for p in parts if p and p != "unspecified").strip()


async def run_literature_qc(hypothesis: str, parsed: dict) -> dict:
    query = _build_query(parsed) or hypothesis
    log("qc", f"query: {query!r}")

    fetches = [_fetch_openalex(query), _fetch_semantic_scholar(query)]
    if is_health_claim(query) or parsed.get("domain") in {"diagnostics", "cell_biology", "gut_health", "microbiology"}:
        fetches.append(_fetch_pubmed(query))

    results = await asyncio.gather(*fetches, return_exceptions=True)

    sources = ["openalex", "semantic_scholar", "pubmed"]
    candidates = []
    for src, batch in zip(sources, results):
        if isinstance(batch, Exception) or not batch:
            continue
        for item in batch:
            candidates.append({
                "title": (item.get("title") or "").strip(),
                "abstract": (item.get("abstract") or item.get("tldr") or item.get("content") or "")[:600],
                "url": item.get("url", ""),
                "year": item.get("year"),
                "source": src,
            })

    log("qc", f"retrieved {len(candidates)} candidates")

    if not candidates:
        return {
            "signal": "not_found",
            "rationale": "No relevant published work surfaced from OpenAlex, Semantic Scholar, or PubMed for this query.",
            "references": [],
        }

    candidates = candidates[:12]
    listing = "\n\n".join(
        f"[{i}] ({c['source']}, {c.get('year') or 'n.d.'}) {c['title']}\n    {c['abstract']}"
        for i, c in enumerate(candidates)
    )

    judgment = chat_json(
        NOVELTY_PROMPT.format(hypothesis=hypothesis, candidates=listing),
        stage="qc",
    )

    signal = judgment.get("signal", "not_found")
    if signal not in {"exact_match_found", "similar_work_exists", "not_found"}:
        signal = "not_found"

    selected = judgment.get("selected_indices") or []
    notes = judgment.get("similarity_notes") or {}

    references = []
    for idx in selected[:3]:
        try:
            i = int(idx)
            c = candidates[i]
        except (ValueError, IndexError, TypeError):
            continue
        references.append({
            "title": c["title"],
            "url": c["url"],
            "year": c.get("year"),
            "source": c["source"],
            "similarity_note": str(notes.get(str(i), "")),
        })

    log("qc", f"signal={signal} | refs={len(references)}")
    return {
        "signal": signal,
        "rationale": judgment.get("rationale", ""),
        "references": references,
    }
