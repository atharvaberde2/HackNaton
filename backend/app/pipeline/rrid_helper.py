"""Annotate cell-line and antibody materials with a stub authentication note
when one is missing. Pairs with realism_linter.py — the linter info-flags the
absence; this helper writes a placeholder marker the user can fill in.

Doesn't fabricate real RRIDs; only adds an actionable reminder that mirrors
ASN-0002 / Cellosaurus / Antibody Registry expectations.
"""
import re

_HAS_RRID_AB = re.compile(r"RRID\s*:\s*AB[_-]?\d+", re.I)
_HAS_CVCL = re.compile(r"\b(CVCL[_-]?[A-Z0-9]+|Cellosaurus)\b", re.I)
_ANTIBODY = re.compile(r"\banti[- ]\w", re.I)

_CELL_NOTE = " | Authenticate via STR + mycoplasma (ASN-0002); look up Cellosaurus RRID (CVCL_xxxx)."
_AB_NOTE = " | Add antibody RRID:AB_xxxxxx from antibodyregistry.org for clone identity."


def annotate_materials_with_rrid_stub(materials: list[dict]) -> list[dict]:
    """Mutates and returns the input list. Idempotent — won't re-append if the
    stub or a real RRID/CVCL is already present."""
    for m in materials:
        category = (m.get("category") or "").lower()
        notes = m.get("notes") or ""
        name = m.get("name") or ""
        if category == "cell_line" and not _HAS_CVCL.search(notes) and "ASN-0002" not in notes:
            m["notes"] = (notes + _CELL_NOTE).strip(" |").strip()
            continue
        if _ANTIBODY.search(name) and not _HAS_RRID_AB.search(notes) and "antibodyregistry" not in notes.lower():
            m["notes"] = (notes + _AB_NOTE).strip(" |").strip()
    return materials
