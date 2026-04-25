"""Find real published protocols to ground the synthesized methodology.

Searches protocols.io, bio-protocol.org, Nature Protocols, and JOVE via Exa.
Returns title + URL + snippet for each hit. The protocol synthesizer then cites
these directly in its generated steps.
"""
import asyncio
import re

from app.logging_utils import log
from app.pipeline.grounding.exa_search import exa_search

PROTOCOL_DOMAINS = [
    "protocols.io",
    "bio-protocol.org",
    "nature.com",         # Nature Protocols
    "jove.com",
    "openwetware.org",
]


def _classify(url: str) -> str:
    u = url.lower()
    if "protocols.io" in u:        return "protocols.io"
    if "bio-protocol.org" in u:    return "bio-protocol"
    if "nature.com/nprot" in u or "nature.com/articles/nprot" in u: return "nature_protocols"
    if "jove.com" in u:            return "JoVE"
    if "openwetware.org" in u:     return "OpenWetWare"
    return "other"


def _extract_doi(url: str, title: str = "") -> str:
    for hay in (url, title):
        m = re.search(r"10\.\d{4,9}/[^\s\"<>]+", hay)
        if m:
            return m.group(0).rstrip(".,)")
    return ""


async def find_protocols(parsed: dict, hypothesis: str, *, max_results: int = 6) -> list[dict]:
    """Search protocol repositories using terms from the parsed hypothesis."""
    intervention = parsed.get("intervention", "")
    model_system = parsed.get("model_system", "")
    outcome      = parsed.get("outcome_metric", "")

    query_parts = [p for p in (intervention, model_system, outcome) if p and p != "unspecified"]
    query = " ".join(query_parts) or hypothesis
    log("ground_proto", f"query: {query!r}")

    results = await exa_search(
        query, num_results=max_results, include_domains=PROTOCOL_DOMAINS, with_text=True,
    )

    grounded = []
    for r in results:
        url = (r.get("url") or "").strip()
        title = (r.get("title") or "").strip()
        snippet = (r.get("text") or "")[:500].strip()
        if not url or not title:
            continue
        grounded.append({
            "source":  _classify(url),
            "title":   title,
            "url":     url,
            "doi":     _extract_doi(url, title),
            "snippet": snippet,
        })

    log("ground_proto", f"→ {len(grounded)} protocol references")
    return grounded
