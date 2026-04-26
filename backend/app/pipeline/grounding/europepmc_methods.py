"""Europe PMC verbatim methods extraction.

For OA papers, GET /{pmcid}/fullTextXML returns JATS XML where the methods
section lives under <sec sec-type="methods">. We pull verbatim <p> text and
hand it to the protocol synthesizer as a `methods_excerpt` so the LLM adapts a
real methodology paragraph instead of inventing one.

No auth required.
"""
import asyncio
import re
import xml.etree.ElementTree as ET
from typing import Optional

import httpx

from app.logging_utils import log

_BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest"
_TIMEOUT_S = 12.0
_BROWSER = {
    "User-Agent": "SourceChain/1.0 (research; europepmc-grounding)",
    "Accept": "application/xml,application/json,text/xml;q=0.9,*/*;q=0.5",
}

_NS_RE = re.compile(r"^\{[^}]+\}")


def _localname(tag: str) -> str:
    return _NS_RE.sub("", tag or "")


def _all_text(el: ET.Element) -> str:
    parts: list[str] = []
    if el.text:
        parts.append(el.text)
    for child in list(el):
        parts.append(_all_text(child))
        if child.tail:
            parts.append(child.tail)
    return "".join(parts)


def _is_methods_sec(sec: ET.Element) -> bool:
    sec_type = (sec.attrib.get("sec-type") or "").lower()
    if "method" in sec_type or sec_type in {"materials|methods", "experimental"}:
        return True
    # Fallback: look at the first <title>
    for child in list(sec):
        if _localname(child.tag) == "title":
            t = (_all_text(child) or "").strip().lower()
            if any(k in t for k in ("methods", "materials and methods", "experimental procedures",
                                    "experimental section")):
                return True
            return False
    return False


def _find_methods_text(root: ET.Element, cap: int = 4000) -> str:
    chunks: list[str] = []
    # JATS articles wrap body content under <body>; iterate top-level <sec>.
    for sec in root.iter():
        if _localname(sec.tag) != "sec":
            continue
        if not _is_methods_sec(sec):
            continue
        for p in sec.iter():
            if _localname(p.tag) != "p":
                continue
            text = re.sub(r"\s+", " ", _all_text(p)).strip()
            if text:
                chunks.append(text)
        if chunks:
            break  # first matching methods section wins
    full = "\n\n".join(chunks).strip()
    return full[:cap]


async def fetch_methods_for_pmcid(pmcid: str) -> str:
    """Return verbatim methods text (≤ 4000 chars) or '' on failure."""
    if not pmcid:
        return ""
    if not pmcid.upper().startswith("PMC"):
        pmcid = f"PMC{pmcid}"
    url = f"{_BASE}/{pmcid}/fullTextXML"
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT_S) as c:
            r = await c.get(url, headers=_BROWSER)
        if r.status_code != 200:
            log("europepmc", f"HTTP {r.status_code} for {pmcid}")
            return ""
        try:
            root = ET.fromstring(r.text)
        except ET.ParseError as e:
            log("europepmc", f"parse error for {pmcid}: {e}")
            return ""
        text = _find_methods_text(root)
        if text:
            log("europepmc", f"✓ {pmcid} → {len(text)} chars of methods")
        else:
            log("europepmc", f"✗ {pmcid} → no methods section detected")
        return text
    except Exception as e:
        log("europepmc", f"error fetching {pmcid}: {type(e).__name__}: {e}")
        return ""


async def search_methods(query: str, *, max_results: int = 4) -> list[dict]:
    """Search Europe PMC for OA papers with PMCIDs matching the query.
    For each top hit, also pull a 4-kchar methods excerpt.
    Returns list of {pmcid, title, year, doi, url, methods_excerpt}."""
    if not query.strip():
        return []
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT_S) as c:
            r = await c.get(
                f"{_BASE}/search",
                params={
                    "query": f"({query}) AND HAS_FT:Y AND OPEN_ACCESS:Y",
                    "format": "json",
                    "resultType": "lite",
                    "pageSize": max_results,
                },
                headers=_BROWSER,
            )
        if r.status_code != 200:
            log("europepmc", f"search HTTP {r.status_code}: {r.text[:160]}")
            return []
        data = r.json()
        hits = (data.get("resultList") or {}).get("result") or []
    except Exception as e:
        log("europepmc", f"search error: {type(e).__name__}: {e}")
        return []

    items: list[dict] = []
    for h in hits[:max_results]:
        pmcid = h.get("pmcid") or ""
        if not pmcid:
            continue
        items.append({
            "pmcid": pmcid,
            "title": h.get("title", "") or "",
            "year": int(h.get("pubYear")) if (h.get("pubYear") or "").isdigit() else None,
            "doi": h.get("doi", "") or "",
            "url": f"https://europepmc.org/article/PMC/{pmcid.replace('PMC','')}",
            "methods_excerpt": "",
        })

    # Fan-out methods fetches in parallel
    excerpts = await asyncio.gather(
        *[fetch_methods_for_pmcid(it["pmcid"]) for it in items],
        return_exceptions=True,
    )
    for it, exc in zip(items, excerpts):
        it["methods_excerpt"] = exc if isinstance(exc, str) else ""

    log("europepmc", f"→ {sum(1 for it in items if it['methods_excerpt'])} / {len(items)} hits with methods")
    return items
