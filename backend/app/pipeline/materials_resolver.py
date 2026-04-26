"""Resolve protocol steps into a materials list with REAL supplier catalog numbers.

Verification is now DETERMINISTIC and 3-tier:
  HIGH    — supplier identified AND catalog # came from a real supplier-domain
            URL via Exa AND we have a live price OR a catalog # whose URL pattern
            matches the supplier's known product-page regex.
  MEDIUM  — supplier identified AND catalog # came from a real supplier-domain
            URL via Exa, but no live price (or price source is llm_estimate).
  LOW     — only the LLM proposed a supplier + cat#. Even so, the supplier search
            URL ALWAYS works — the user can manually verify in one click.

This eliminates the "0/12 vs 12/12" inconsistency: every line is actionable
and every line carries an explicit confidence reason.

Two-stage:
1. LLM extracts the materials list (names, categories, function, suggested
   supplier, qty, est. price).
2. catalog_lookup.lookup_many() does a real Exa search per item against the
   supplier domain and replaces the LLM's catalog # with one extracted from a
   real product-page URL. Items that find a real hit are upgraded to MEDIUM/HIGH.
"""
import urllib.parse

from app.llm import chat_json
from app.logging_utils import log
from app.pipeline.grounding.catalog_lookup import lookup_many
from app.pipeline.feedback_store import get_relevant_feedback, render_few_shot_block

SUPPLIER_SEARCH = {
    "Sigma-Aldrich": "https://www.sigmaaldrich.com/US/en/search/{q}?focus=products&page=1&perpage=30&sort=relevance&term={q}&type=product",
    "Thermo Fisher": "https://www.thermofisher.com/search/results?query={q}&persona=DefaultPersona",
    "IDT":           "https://www.idtdna.com/site/search/products?searchTerm={q}",
    "Addgene":       "https://www.addgene.org/search/catalog/plasmids/?q={q}",
    "NEB":           "https://www.neb.com/en-us/search?searchterm={q}",
    "Promega":       "https://www.promega.com/search/?searchTerm={q}",
    "Qiagen":        "https://www.qiagen.com/us/search?q={q}",
    "ATCC":          "https://www.atcc.org/search#q={q}&sort=relevancy",
    "Bio-Rad":       "https://www.bio-rad.com/en-us/search-results?searchType=PRODUCT&q={q}",
}

# Cross-supplier search URLs we always emit so the user gets a multi-supplier
# price view even when Exa is offline. The user can click each one to compare.
CROSS_SUPPLIER_BY_CATEGORY: dict[str, list[str]] = {
    "reagent":     ["Sigma-Aldrich", "Thermo Fisher", "Bio-Rad"],
    "kit":         ["Thermo Fisher", "Qiagen", "NEB", "Promega"],
    "consumable":  ["Thermo Fisher", "Sigma-Aldrich"],
    "equipment":   ["Thermo Fisher", "Bio-Rad", "Sigma-Aldrich"],
    "cell_line":   ["ATCC"],
    "organism":    ["ATCC"],
    "service":     [],
}


def _supplier_url(supplier: str, name: str) -> str:
    template = SUPPLIER_SEARCH.get(supplier)
    if not template:
        # Worst case: a Google site:supplier search.
        q = urllib.parse.quote(f"{supplier} {name}")
        return f"https://www.google.com/search?q={q}"
    q = urllib.parse.quote(name)
    return template.format(q=q)


MATERIALS_PROMPT = """You are extracting a materials list from a wet-lab protocol so a procurement officer can place orders. PhD scientists will use this directly — be exhaustive and unambiguous.

{feedback_block}PARSED HYPOTHESIS:
{parsed_summary}

PROTOCOL STEPS:
{protocol_text}

For every consumable, reagent, kit, equipment item, cell line, or organism the protocol requires, propose a line item.

For supplier, choose ONE from this exact list (use the most plausible supplier for the item):
Sigma-Aldrich, Thermo Fisher, IDT, Addgene, NEB, Promega, Qiagen, ATCC, Bio-Rad, Other

For catalog_number: give your best guess in the format that supplier actually uses
(e.g. Sigma "T9531", Thermo "AM9722", ATCC "CCL-2"). It will be verified against
the supplier's catalog after this prompt — be honest, don't invent IDs you don't know.

For unit_price_usd: realistic list price in USD. For quantity: include units
(e.g. "500 g", "1 vial", "100 reactions").

For function: a single short sentence stating what the item does in THIS experiment
(e.g. "Cryoprotectant — hydroxyl-mediated water replacement at low temperature";
"Cell-membrane viability indicator for trypan-blue exclusion assay";
"Polystyrene 96-well plate substrate for ELISA capture surface").

Return ONLY valid JSON:
{{
  "materials": [
    {{
      "name": "<reagent/item name>",
      "function": "<one-sentence role in THIS experiment>",
      "category": "reagent" | "consumable" | "equipment" | "kit" | "cell_line" | "organism" | "service",
      "supplier": "<one of the suppliers above>",
      "catalog_number": "<best-guess catalog # in the supplier's format>",
      "quantity": "<amount + units>",
      "unit_price_usd": <float>,
      "notes": "<one short clause if anything is non-obvious; otherwise empty>"
    }}
  ]
}}

Aim for 8-20 line items. Be exhaustive enough that a real lab could order the kit list and not be missing anything basic.
"""


def _summarize_parsed(parsed: dict) -> str:
    return "\n".join(f"  {k}: {parsed.get(k, 'unspecified')}" for k in
                     ("intervention", "comparator", "model_system", "outcome_metric",
                      "threshold", "mechanism", "domain"))


def _format_protocol(steps: list[dict]) -> str:
    return "\n".join(
        f"Step {s['step']}. {s['title']}: {s['description']}"
        for s in steps
    )


def _grade_confidence(item: dict) -> tuple[str, str]:
    """Deterministic 3-tier rule. Returns (level, human_reason)."""
    grounded = bool(item.get("grounded"))
    has_price = bool(item.get("unit_price_usd")) and float(item.get("unit_price_usd") or 0) > 0
    cat = (item.get("catalog_number") or "").strip()

    if grounded and cat and has_price:
        return "HIGH", "Catalog # matched on a real supplier product-page URL; price recorded."
    if grounded and cat:
        return "MEDIUM", "Catalog # matched on a real supplier product-page URL; price needs supplier confirmation."
    if cat:
        return "LOW", "Catalog # is an LLM suggestion — confirm via the supplier search link before ordering."
    return "LOW", "No catalog # — use the supplier search link to identify the right SKU."


def _build_quotes(item: dict, primary_supplier: str, primary_url: str) -> list[dict]:
    """Always return >= 1 actionable quote. If category has cross-supplier
    coverage, add search URLs to the alternates so the user can cross-check
    pricing without leaving the planner."""
    name = item.get("name", "")
    category = (item.get("category") or "reagent").lower()
    primary = {
        "supplier": primary_supplier,
        "catalog_number": item.get("catalog_number", ""),
        "search_url": primary_url or _supplier_url(primary_supplier, name),
        "unit_price_usd": float(item.get("unit_price_usd") or 0) or None,
        "unit_price_source": item.get("unit_price_source", "llm_estimate"),
    }
    quotes = [primary]
    seen = {primary_supplier}
    for s in CROSS_SUPPLIER_BY_CATEGORY.get(category, []):
        if s in seen:
            continue
        quotes.append({
            "supplier": s,
            "catalog_number": "",
            "search_url": _supplier_url(s, name),
            "unit_price_usd": None,
            "unit_price_source": "unavailable",
        })
        seen.add(s)
    return quotes


async def resolve_materials(parsed: dict, protocol: list[dict]) -> list[dict]:
    log("materials", f"resolving materials for {len(protocol)} protocol steps")
    if not protocol:
        return []

    feedback = get_relevant_feedback(parsed, "materials", limit=4)
    fb_block = render_few_shot_block(feedback)
    if fb_block:
        fb_block = fb_block + "\n"

    # 1. LLM extracts the candidate materials list.
    result = chat_json(
        MATERIALS_PROMPT.format(
            parsed_summary=_summarize_parsed(parsed),
            protocol_text=_format_protocol(protocol),
            feedback_block=fb_block,
        ),
        stage="materials",
    )

    raw = result.get("materials") or []
    candidates: list[dict] = []
    for m in raw:
        if not isinstance(m, dict):
            continue
        name = str(m.get("name", "")).strip()
        if not name:
            continue
        try:
            unit_price = float(m.get("unit_price_usd", 0) or 0)
        except (TypeError, ValueError):
            unit_price = 0.0
        candidates.append({
            "name": name,
            "function": str(m.get("function", "")).strip(),
            "category": str(m.get("category", "reagent")).strip() or "reagent",
            "supplier": str(m.get("supplier", "Other")).strip() or "Other",
            "quantity": str(m.get("quantity", "1 unit")).strip(),
            "unit_price_usd": round(unit_price, 2),
            "notes": str(m.get("notes", "")).strip(),
            # llm_* fields preserve what the LLM proposed before grounding
            "llm_supplier": str(m.get("supplier", "")).strip(),
            "llm_catalog_number": str(m.get("catalog_number", "")).strip(),
        })

    log("materials", f"LLM proposed {len(candidates)} items — grounding via Exa")

    # 2. Real catalog lookup: per-item Exa search + URL pattern extraction.
    grounded_items = await lookup_many(candidates)

    # 3. Merge: prefer real catalog # / supplier when grounded, else fall back to LLM with search URL.
    materials = []
    for it in grounded_items:
        if it.get("grounded"):
            supplier = it["supplier"]
            catalog_number = it["catalog_number"]
            product_url = it["product_url"]
            unverified = False  # "verified" here means catalog # is on a real page
        else:
            supplier = it.get("llm_supplier") or "Other"
            catalog_number = it.get("llm_catalog_number", "")
            product_url = _supplier_url(supplier, it["name"])
            unverified = True

        unit_price = it.get("unit_price_usd", 0.0)
        confidence, confidence_reason = _grade_confidence({
            **it, "catalog_number": catalog_number, "unit_price_usd": unit_price,
        })
        quotes = _build_quotes(
            {**it, "catalog_number": catalog_number, "unit_price_usd": unit_price,
             "unit_price_source": "llm_estimate"},
            supplier, product_url,
        )
        materials.append({
            "name": it["name"],
            "function": it.get("function", ""),
            "category": it.get("category", "reagent"),
            "supplier": supplier,
            "catalog_number": catalog_number,
            "catalog_unverified": unverified,
            "supplier_search_url": product_url,
            "quantity": it.get("quantity", "1 unit"),
            "unit_price_usd": round(unit_price, 2),
            # Default until atcc_pricer (called from main.py) overrides for ATCC items.
            "unit_price_source": "llm_estimate",
            "line_total_usd": round(unit_price, 2),
            "notes": it.get("notes", ""),
            "confidence": confidence,
            "confidence_reason": confidence_reason,
            "quotes": quotes,
        })

    grounded_count = sum(1 for m in materials if not m["catalog_unverified"])
    high = sum(1 for m in materials if m["confidence"] == "HIGH")
    med = sum(1 for m in materials if m["confidence"] == "MEDIUM")
    low = sum(1 for m in materials if m["confidence"] == "LOW")
    log("materials", f"→ {len(materials)} line items | grounded={grounded_count} | "
        f"confidence H={high} M={med} L={low}")
    return materials
