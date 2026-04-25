"""Thin async wrapper around Exa search. Returns raw results — callers parse."""
import os
import httpx

from app.logging_utils import log

EXA_BASE = "https://api.exa.ai"
TIMEOUT_S = 15.0


def _headers() -> dict[str, str]:
    key = os.environ.get("EXA_API_KEY", "").strip().strip('"')
    return {"x-api-key": key, "Content-Type": "application/json"}


async def exa_search(query: str, *, num_results: int = 5,
                     include_domains: list[str] | None = None,
                     with_text: bool = False) -> list[dict]:
    """Returns Exa search results (url, title, publishedDate, [text])."""
    body: dict = {
        "query": query,
        "numResults": num_results,
        "useAutoprompt": True,
    }
    if include_domains:
        body["includeDomains"] = include_domains
    if with_text:
        body["contents"] = {"text": {"maxCharacters": 1500}}

    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_S) as c:
            r = await c.post(f"{EXA_BASE}/search", headers=_headers(), json=body)
        if r.status_code != 200:
            log("exa", f"HTTP {r.status_code}: {r.text[:200]}")
            return []
        return r.json().get("results", []) or []
    except Exception as e:
        log("exa", f"error: {type(e).__name__}: {e}")
        return []
