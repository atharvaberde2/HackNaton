"""
Two-sided web retrieval via Exa.

The supportive and refutative queries fire as independent HTTP calls through
asyncio.gather — they NEVER block each other. Every result is stance-tagged
immediately so side identity is never lost downstream.
"""
import os
import asyncio
import httpx

from app.logging_utils import log

EXA_BASE = "https://api.exa.ai"
MAX_PER_SIDE = 5
TIMEOUT_S = 20.0

def _headers() -> dict[str, str]:
    key = os.environ.get("EXA_API_KEY", "").strip().strip('"')
    return {"x-api-key": key, "Content-Type": "application/json"}


def _source_type_from_url(url: str) -> str:
    u = url.lower()
    if any(d in u for d in ("who.int", "cdc.gov", "nih.gov", "cochrane.org",
                            "iarc.fr", "fda.gov", "nhs.uk", "ema.europa.eu")):
        return "major_body"
    if any(d in u for d in (".gov", "europa.eu")):
        return "government_doc"
    if "wikipedia.org" in u or "britannica.com" in u:
        return "encyclopedia"
    if any(d in u for d in ("doi.org", "pubmed", "ncbi.nlm.nih.gov", "arxiv.org",
                            "nature.com", "sciencedirect.com", "springer.com",
                            "wiley.com", "cell.com", "bmj.com", "thelancet.com")):
        return "primary_paper"
    if any(d in u for d in ("reuters.com", "apnews.com", "bbc.", "nytimes.com",
                            "washingtonpost.com", "theguardian.com", "economist.com")):
        return "news"
    return "blog"


async def _fetch_side(query: str, stance: str) -> list[dict]:
    """Fetch one side (supportive OR refutative) from Exa. Tag every result with its stance."""
    body = {
        "query": query,
        "numResults": MAX_PER_SIDE,
        "useAutoprompt": True,
        "contents": {"text": {"maxCharacters": 1200}},
    }
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_S) as c:
            r = await c.post(f"{EXA_BASE}/search", headers=_headers(), json=body)
        if r.status_code != 200:
            log("web", f"Exa {stance} HTTP {r.status_code}: {r.text[:200]}")
            return []
        raw = r.json().get("results", []) or []
    except Exception as e:
        log("web", f"Exa {stance} error: {type(e).__name__}: {e}")
        return []

    out: list[dict] = []
    for item in raw:
        url = item.get("url", "") or ""
        text = item.get("text", "") or ""
        out.append({
            "url":         url,
            "title":       item.get("title", "") or "",
            "content":     text,
            "abstract":    text,
            "source_type": _source_type_from_url(url),
            "_stance":     stance,
            "_query":      query,
            "published":   (item.get("publishedDate") or "")[:10],
        })
    return out


async def retrieve_web_both_sides(queries: dict[str, str]) -> dict[str, list[dict]]:
    """
    Fire supportive and refutative queries in parallel. Returns separate buckets.
    Never pads an empty side — asymmetry is a truth signal.
    """
    log("web", f"firing Exa searches in parallel: sup='{queries['supportive']}' | ref='{queries['refutative']}'")
    supportive_results, refutative_results = await asyncio.gather(
        _fetch_side(queries["supportive"], stance="SUPPORTS"),
        _fetch_side(queries["refutative"], stance="REFUTES"),
    )
    log("web", f"yield → supportive={len(supportive_results)}  refutative={len(refutative_results)}")
    return {
        "supportive": supportive_results,
        "refutative": refutative_results,
    }
