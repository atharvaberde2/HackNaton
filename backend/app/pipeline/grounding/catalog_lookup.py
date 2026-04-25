"""Real catalog lookup. For each material name, search supplier sites via Exa
and extract the catalog number from the product-page URL.

This eliminates LLM-guessed catalog numbers. Every returned catalog # comes from
a real product page URL on the supplier's domain.
"""
import re
import asyncio
from typing import Optional

from app.logging_utils import log
from app.pipeline.grounding.exa_search import exa_search

# Catalog numbers must look like real catalog IDs — not 2-letter language/country
# segments that appear in URLs like /in/en/A5669801 or /tw/zt/V13154.
_COUNTRY_CODE = re.compile(r"^(?:IN|KR|TW|US|UK|GB|CA|JP|DE|FR|CN|HK|EN|ZH|ZT|JA|FR|ES|RU|MX|AU|IT|NL|BE|AT|CH|SE|DK|NO|FI|PL|CZ|HU|GR|TR|IL|AE|SA|EG|ZA|BR|AR|CL|CO|PE|VE|TH|VN|ID|MY|PH|SG|TW|KR|JP)$", re.I)

def _looks_like_catalog(s: str) -> bool:
    """Filter out URL-path noise (country codes, language codes) that the regex may capture."""
    s = s.strip()
    if len(s) < 4:
        return False
    if _COUNTRY_CODE.match(s):
        return False
    # Real catalog numbers always contain a digit
    if not any(ch.isdigit() for ch in s):
        return False
    return True


_TOKEN_RE = re.compile(r"[a-z0-9]+", re.I)
_GENERIC_TOKENS = {
    "kit", "assay", "buffer", "solution", "powder", "stock", "grade",
    "cell", "cells", "mouse", "human", "anti", "and", "the", "for",
    "from", "with", "without", "type", "high", "low", "free", "pure",
    "sterile", "bioreagent", "reagent", "reagents", "pack", "vial",
    "supplemented", "research", "use", "size", "small", "large",
}

def _semantic_match(name: str, product_title: str) -> bool:
    """Reject obviously-wrong hits where the product page title shares no
    meaningful token with the material name (e.g. material 'ELISA kit' but page
    title 'qPCR master mix'). Generic words like 'kit', 'buffer' don't count."""
    if not product_title:
        return False  # title was missing — too risky
    name_toks = {t.lower() for t in _TOKEN_RE.findall(name) if len(t) >= 4}
    title_toks = {t.lower() for t in _TOKEN_RE.findall(product_title) if len(t) >= 4}
    name_meaningful = name_toks - _GENERIC_TOKENS
    title_meaningful = title_toks - _GENERIC_TOKENS
    if not name_meaningful:
        # Material name is too generic to validate against — accept by default
        return True
    return bool(name_meaningful & title_meaningful)


# Each entry: (supplier_label, [exa includeDomains], [URL regex patterns -> capture group 1 = catalog #])
SUPPLIER_RULES: list[tuple[str, list[str], list[re.Pattern]]] = [
    ("Sigma-Aldrich",
     ["sigmaaldrich.com", "merckmillipore.com"],
     [re.compile(r"sigmaaldrich\.com/[^?#]*?/product/(?:sigma|aldrich|sial|supelco|merck|roche|mm)/([a-z0-9]+)", re.I),
      re.compile(r"sigmaaldrich\.com/[^?#]*?/substance/[^/]+/([a-z0-9]+)", re.I)]),
    ("Thermo Fisher",
     ["thermofisher.com"],
     # /order/catalog/product/[<country>/<lang>/]<CATNUM>[/anything]
     [re.compile(r"thermofisher\.com/order/catalog/product(?:/[a-z]{2}/[a-z]{2})?/([A-Z0-9][A-Z0-9\-]{3,})", re.I),
      re.compile(r"thermofisher\.com/[^?#]*?/(?:product|catalog/product)(?:/[a-z]{2}/[a-z]{2})?/([A-Z0-9][A-Z0-9\-]{3,})", re.I)]),
    ("ATCC",
     ["atcc.org"],
     [re.compile(r"atcc\.org/products/([A-Za-z0-9\-]+)", re.I)]),
    ("Addgene",
     ["addgene.org"],
     [re.compile(r"addgene\.org/(\d+)/?", re.I)]),
    ("NEB",
     ["neb.com"],
     [re.compile(r"neb\.com/[^?#]*?/products?/([a-z0-9\-]+)", re.I)]),
    ("Promega",
     ["promega.com"],
     [re.compile(r"promega\.com/[^?#]*?/products/[^/]+/[^/]+/[^/]+/(?:\?catNum=)?([a-z0-9]+)", re.I)]),
    ("Qiagen",
     ["qiagen.com"],
     [re.compile(r"qiagen\.com/[^?#]*?/(?:products|p)/[^/]*?(\d{5,})", re.I)]),
    ("IDT",
     ["idtdna.com"],
     [re.compile(r"idtdna\.com/[^?#]*?/product/([a-z0-9\-]+)", re.I)]),
    ("Bio-Rad",
     ["bio-rad.com"],
     [re.compile(r"bio-rad\.com/[^?#]*?/product/([a-z0-9\-]+)", re.I)]),
]

CATEGORY_HINTS: dict[str, list[str]] = {
    "cell_line": ["ATCC"],
    "organism":  ["ATCC"],
    "kit":       ["Thermo Fisher", "Qiagen", "Promega", "NEB"],
    "reagent":   ["Sigma-Aldrich", "Thermo Fisher"],
    "consumable":["Thermo Fisher", "Sigma-Aldrich"],
    "equipment": ["Thermo Fisher", "Bio-Rad"],
}


async def _try_supplier(supplier: str, domains: list[str], patterns: list[re.Pattern],
                        material_name: str) -> Optional[dict]:
    results = await exa_search(material_name, num_results=3, include_domains=domains)
    for r in results:
        url = (r.get("url") or "").strip()
        title = (r.get("title") or "").strip()
        if not url:
            continue
        for pat in patterns:
            m = pat.search(url)
            if not m:
                continue
            cat = m.group(1)
            if not _looks_like_catalog(cat):
                continue
            if not _semantic_match(material_name, title):
                log("catalog", f"  rejected {supplier} {cat} — title {title[:60]!r} doesn't match {material_name!r}")
                continue
            return {
                "supplier": supplier,
                "catalog_number": cat.upper() if supplier != "Addgene" else cat,
                "product_url": url,
                "product_title": title,
            }
    return None


async def lookup_one(material_name: str, category: str = "reagent",
                     hint_supplier: str | None = None) -> Optional[dict]:
    """Returns {supplier, catalog_number, product_url, product_title} or None."""
    suppliers_to_try: list[str] = []
    if hint_supplier:
        suppliers_to_try.append(hint_supplier)
    for s in CATEGORY_HINTS.get(category, []):
        if s not in suppliers_to_try:
            suppliers_to_try.append(s)
    # Fallback to all suppliers if nothing tried yet matches
    for s, _, _ in SUPPLIER_RULES:
        if s not in suppliers_to_try:
            suppliers_to_try.append(s)

    rules_by_supplier = {label: (domains, patterns) for label, domains, patterns in SUPPLIER_RULES}

    for supplier in suppliers_to_try[:4]:  # cap network spend
        rule = rules_by_supplier.get(supplier)
        if not rule:
            continue
        domains, patterns = rule
        hit = await _try_supplier(supplier, domains, patterns, material_name)
        if hit:
            log("catalog", f"✓ {material_name!r} → {supplier} {hit['catalog_number']} ({hit['product_url']})")
            return hit

    log("catalog", f"✗ {material_name!r} — no catalog match")
    return None


async def lookup_many(items: list[dict]) -> list[dict]:
    """For each input dict {name, category, supplier}, attach grounding fields:
    {grounded: bool, supplier, catalog_number, product_url, product_title}."""
    sem = asyncio.Semaphore(6)

    async def one(item: dict) -> dict:
        async with sem:
            hit = await lookup_one(item["name"], item.get("category", "reagent"),
                                   hint_supplier=item.get("supplier"))
        if hit:
            return {**item, **hit, "grounded": True}
        return {**item, "grounded": False}

    return await asyncio.gather(*[one(it) for it in items])
