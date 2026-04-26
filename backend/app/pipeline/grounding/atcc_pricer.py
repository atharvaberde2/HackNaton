"""Real-price scraper for ATCC product pages.

ATCC pages do NOT expose JSON-LD (verified 2026-04). The price is rendered as
plain text in the HTML body as `Price: $577.00 EA`. We httpx-GET with a browser
User-Agent and regex-extract that literal substring.

Public API:
  - fetch_atcc_price(product_url) -> Optional[float]
  - price_atcc_materials(materials) -> list[dict]   (mutates and returns the list)

Honesty: returns None on miss; never fabricates. Callers are responsible for
flagging unit_price_source as "atcc_html" only on a successful hit.
"""
import asyncio
import re
from typing import Optional

import httpx

from app.logging_utils import log

_PRICE_RE = re.compile(r"Price\s*:?\s*\$([\d,]+(?:\.\d{2})?)\s*EA", re.I)
_PRODUCT_URL_RE = re.compile(r"atcc\.org/products/", re.I)

_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) "
        "Version/17.0 Safari/605.1.15"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

_TIMEOUT_S = 10.0


async def fetch_atcc_price(product_url: str) -> Optional[float]:
    """GET the ATCC product page, parse `Price: $X.XX EA` from the HTML.
    Returns the float price, or None if missing / fetch fails."""
    if not product_url or not _PRODUCT_URL_RE.search(product_url):
        return None
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT_S, follow_redirects=True) as c:
            r = await c.get(product_url, headers=_BROWSER_HEADERS)
        if r.status_code != 200:
            log("atcc_price", f"HTTP {r.status_code} for {product_url}")
            return None
        m = _PRICE_RE.search(r.text)
        if not m:
            log("atcc_price", f"no price match on {product_url}")
            return None
        raw = m.group(1).replace(",", "")
        try:
            price = float(raw)
        except ValueError:
            log("atcc_price", f"unparseable price {raw!r} on {product_url}")
            return None
        log("atcc_price", f"✓ {product_url} → ${price:.2f}")
        return price
    except Exception as e:
        log("atcc_price", f"error {type(e).__name__}: {e} on {product_url}")
        return None


async def price_atcc_materials(materials: list[dict]) -> list[dict]:
    """For every ATCC material with an atcc.org/products/ URL, pull the live price.

    Mutates the dicts in place AND returns the same list. Sets:
      - unit_price_usd, line_total_usd → real price (on hit)
      - unit_price_source = "atcc_html" (on hit) or "llm_estimate" (on miss / not ATCC)

    Items already pre-set to a non-default unit_price_source are left alone.
    """
    sem = asyncio.Semaphore(4)

    async def one(idx: int, m: dict) -> None:
        supplier = (m.get("supplier") or "").strip()
        url = (m.get("supplier_search_url") or "").strip()
        if supplier != "ATCC" or not _PRODUCT_URL_RE.search(url):
            # Don't change a source that's already been set elsewhere.
            m.setdefault("unit_price_source", "llm_estimate")
            return
        async with sem:
            price = await fetch_atcc_price(url)
        if price is None:
            m["unit_price_source"] = "llm_estimate"
            return
        m["unit_price_usd"] = round(price, 2)
        m["line_total_usd"] = round(price, 2)
        m["unit_price_source"] = "atcc_html"
        # Propagate the live price into the matching ATCC quote (if quotes exist).
        for q in m.get("quotes", []) or []:
            if q.get("supplier") == "ATCC":
                q["unit_price_usd"] = round(price, 2)
                q["unit_price_source"] = "atcc_html"
                break

    await asyncio.gather(*[one(i, m) for i, m in enumerate(materials)])
    hits = sum(1 for m in materials if m.get("unit_price_source") == "atcc_html")
    log("atcc_price", f"→ {hits}/{len(materials)} materials priced from atcc.org")
    return materials
