"""Resolve protocol steps into a materials list with REAL supplier catalog numbers.

Two-stage:
1. LLM extracts the materials list (names, categories, suggested supplier, qty, est. price).
2. catalog_lookup.lookup_many() does a real Exa search per item against the
   supplier domain and replaces the LLM's catalog # with one extracted from a
   real product-page URL. Items that find a real hit are marked grounded=True.
"""
import asyncio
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
}


def _supplier_url(supplier: str, name: str) -> str:
    template = SUPPLIER_SEARCH.get(supplier)
    if not template:
        return ""
    q = urllib.parse.quote(name)
    return template.format(q=q)


MATERIALS_PROMPT = """You are extracting a materials list from a wet-lab protocol so a procurement officer can place orders.

{feedback_block}PARSED HYPOTHESIS:
{parsed_summary}

PROTOCOL STEPS:
{protocol_text}

For every consumable, reagent, kit, equipment item, cell line, or organism the protocol requires, propose a line item.

For supplier, choose ONE from this exact list (use the most plausible supplier for the item):
Sigma-Aldrich, Thermo Fisher, IDT, Addgene, NEB, Promega, Qiagen, ATCC, Other

For catalog_number: give your best guess in the format that supplier actually uses
(e.g. Sigma "T9531", Thermo "AM9722", ATCC "CCL-2"). Mark every catalog number as
unverified — a scientist will confirm against the supplier search link.

For unit_price_usd: realistic list price in USD. For quantity: include units
(e.g. "500 g", "1 vial", "100 reactions").

Return ONLY valid JSON:
{{
  "materials": [
    {{
      "name": "<reagent/item name>",
      "category": "reagent" | "consumable" | "equipment" | "kit" | "cell_line" | "organism" | "service",
      "supplier": "<one of the suppliers above>",
      "catalog_number": "<best-guess catalog # in the supplier's format>",
      "quantity": "<amount + units>",
      "unit_price_usd": <float>,
      "notes": "<one short clause if anything is non-obvious; otherwise empty>"
    }}
  ]
}}

Aim for 8-20 line items. Be exhaustive enough that a real lab could order the kit list and not be missing anything basic (gloves, tips, plates etc. counted as one consumable line each only if the protocol genuinely needs them called out).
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
            unverified = False
        else:
            supplier = it.get("llm_supplier") or "Other"
            catalog_number = it.get("llm_catalog_number", "")
            product_url = _supplier_url(supplier, it["name"])
            unverified = True

        unit_price = it.get("unit_price_usd", 0.0)
        materials.append({
            "name": it["name"],
            "category": it.get("category", "reagent"),
            "supplier": supplier,
            "catalog_number": catalog_number,
            "catalog_unverified": unverified,
            "supplier_search_url": product_url,
            "quantity": it.get("quantity", "1 unit"),
            "unit_price_usd": round(unit_price, 2),
            "line_total_usd": round(unit_price, 2),
            "notes": it.get("notes", ""),
        })

    grounded_count = sum(1 for m in materials if not m["catalog_unverified"])
    log("materials", f"→ {len(materials)} line items | {grounded_count} grounded with real catalog #")
    return materials
