"""Operational-Realism Linter.

Pure regex/rule pass over a generated experiment plan. Surfaces the kind of
mistakes a wet-lab PI catches in 30 seconds when scanning an LLM-written
protocol: RPM without × g, buffer pH outside the buffer's pKa ± 1, missing
killer controls, missing RRID/STR/mycoplasma authentication, biosafety
hand-waves, weak stat design.

No LLM calls. Must be fast (< 50 ms).

Public API:
  lint_plan(parsed, protocol_steps, materials, validation) -> list[dict]

Each returned dict matches the RealismFlag pydantic shape:
  severity ∈ {error, warning, info}
  category ∈ {centrifugation, buffer_chemistry, cell_culture_density,
              cell_culture_timing, missing_control, missing_rrid,
              missing_biosafety, missing_authentication, stat_design, other}
  message, location, suggested_fix, excerpt
"""
import re
from typing import Iterable

# ─────────── Centrifugation ───────────
_RPM_RE = re.compile(r"(\d{2,5})\s*rpm\b", re.I)
_XG_RE = re.compile(r"\d{2,6}\s*[×x]\s*g\b", re.I)
_ROTOR_RE = re.compile(r"\b(rotor|swinging[- ]bucket|fixed[- ]angle|microfuge)\b", re.I)

# ─────────── Buffer chemistry ───────────
# Pattern matches buffer name then pH within ~80 chars on either side.
_BUFFER_PH_RE = re.compile(
    r"\b(PBS|TBS|HEPES|TAE|TBE|Tris(?:[- ]HCl)?|MOPS|MES|bicarbonate)\b"
    r"[^\n]{0,80}?pH\s*([0-9]+(?:\.[0-9]+)?)",
    re.I,
)
_BUFFER_OK_RANGE: dict[str, tuple[float, float]] = {
    "HEPES":      (6.5, 8.5),
    "Tris":       (7.0, 9.0),
    "Tris-HCl":   (7.0, 9.0),
    "MES":        (5.5, 6.7),
    "MOPS":       (6.5, 7.9),
    "TAE":        (8.0, 8.5),
    "TBE":        (8.0, 8.5),
    "PBS":        (7.2, 7.4),
    "TBS":        (7.4, 7.6),
    "bicarbonate": (8.0, 9.0),
}
_PKA_TABLE = {
    "HEPES": 7.5, "Tris": 8.1, "Tris-HCl": 8.1, "MES": 6.1, "MOPS": 7.2,
}

# ─────────── Cell density ───────────
_CELL_DENSITY_RE = re.compile(
    r"(\d+(?:[\.,]\d+)?)\s*[xX×]\s*10\^?(\d+)\s*cells?\s*(?:per|/)\s*(well|cm2|cm²|mL|ml)",
    re.I,
)

# ─────────── Cell-culture timing ───────────
_STABLE_SELECT_RE = re.compile(
    r"stable\s+(?:selection|cell\s*line|clones?)\b[^\n]{0,80}?(?:within|in|after)?\s*(24|48|72)\s*h(?:our)?s?\b",
    re.I,
)

# ─────────── Antibody / cell-line / RRID detection ───────────
_RRID_AB_RE = re.compile(r"RRID\s*:\s*AB[_-]?\d+", re.I)
_RRID_CVCL_RE = re.compile(r"\b(CVCL[_-]?[A-Z0-9]+|Cellosaurus)\b", re.I)
_ANTIBODY_NAME_RE = re.compile(r"\banti[- ]\w", re.I)
_HUMAN_LINE_RE = re.compile(r"\b(HeLa|HEK\s*293|Jurkat|U2OS|MCF[- ]?7|HEK293T|A549|K562|THP[- ]?1|SH[- ]SY5Y)\b", re.I)

# ─────────── Statistical design ───────────
_HAS_NUMBER_RE = re.compile(r"\d")


def _excerpt(text: str, span: tuple[int, int], pad: int = 30, cap: int = 120) -> str:
    s = max(0, span[0] - pad)
    e = min(len(text), span[1] + pad)
    snippet = text[s:e].strip().replace("\n", " ")
    if len(snippet) > cap:
        snippet = snippet[: cap - 1] + "…"
    return snippet


def _flag(severity: str, category: str, message: str,
          location: str = "", suggested_fix: str = "", excerpt: str = "") -> dict:
    return {
        "severity": severity,
        "category": category,
        "message": message,
        "location": location,
        "suggested_fix": suggested_fix,
        "excerpt": excerpt,
    }


def _lint_centrifugation(steps: list[dict]) -> Iterable[dict]:
    for s in steps:
        desc = s.get("description", "") or ""
        m = _RPM_RE.search(desc)
        if not m:
            continue
        if _XG_RE.search(desc) or _ROTOR_RE.search(desc):
            continue
        yield _flag(
            "warning", "centrifugation",
            f"Centrifuge speed given as RPM without ×g or rotor type — RPM is rotor-dependent and unreproducible.",
            location=f"protocol step {s.get('step', '?')}",
            suggested_fix="Specify '300 × g, 5 min, 4 °C, swinging-bucket rotor' instead of (or in addition to) RPM.",
            excerpt=_excerpt(desc, m.span()),
        )


def _lint_buffer_ph(steps: list[dict]) -> Iterable[dict]:
    for s in steps:
        desc = s.get("description", "") or ""
        for m in _BUFFER_PH_RE.finditer(desc):
            buf = m.group(1)
            try:
                ph = float(m.group(2))
            except ValueError:
                continue
            # Normalise common variants
            key = buf
            if key.lower().startswith("tris"):
                key = "Tris-HCl" if "hcl" in key.lower() else "Tris"
            ok = _BUFFER_OK_RANGE.get(key)
            if not ok:
                continue
            lo, hi = ok
            if lo <= ph <= hi:
                continue
            pka = _PKA_TABLE.get(key)
            pka_note = f" (pKa ≈ {pka})" if pka else ""
            yield _flag(
                "error", "buffer_chemistry",
                f"{buf} buffer at pH {ph:.2f} is outside its useful range {lo:.1f}–{hi:.1f}{pka_note} — buffering capacity collapses.",
                location=f"protocol step {s.get('step', '?')}",
                suggested_fix=f"Use a different buffer or move pH back into {lo:.1f}–{hi:.1f}.",
                excerpt=_excerpt(desc, m.span()),
            )


def _lint_cell_density(parsed: dict, steps: list[dict]) -> Iterable[dict]:
    domain = (parsed.get("domain") or "").lower()
    model = (parsed.get("model_system") or "").lower()
    if "cell" not in model and domain not in {"cell_biology", "diagnostics", "gut_health", "microbiology"}:
        return
    for s in steps:
        desc = s.get("description", "") or ""
        for m in _CELL_DENSITY_RE.finditer(desc):
            try:
                count = float(m.group(1).replace(",", "."))
                exp = int(m.group(2))
            except ValueError:
                continue
            container = m.group(3).lower()
            cells_total = count * (10 ** exp)
            if container == "well" and cells_total >= 1e6:
                yield _flag(
                    "warning", "cell_culture_density",
                    f"{count:g}×10^{exp} cells per well in a 96-well plate is well above confluence — well-volume cap ≈ 100 µL holds <2×10^5 cells.",
                    location=f"protocol step {s.get('step', '?')}",
                    suggested_fix="Reduce to ~2–5×10^4 cells/well for a 96-well plate, or move up to 6-/12-well format.",
                    excerpt=_excerpt(desc, m.span()),
                )


def _lint_timing(steps: list[dict]) -> Iterable[dict]:
    for s in steps:
        desc = s.get("description", "") or ""
        m = _STABLE_SELECT_RE.search(desc)
        if not m:
            continue
        yield _flag(
            "warning", "cell_culture_timing",
            f"Stable selection in {m.group(1)} h is biologically implausible — antibiotic selection of stable clones typically requires 10–14 days.",
            location=f"protocol step {s.get('step', '?')}",
            suggested_fix="Allow 10–14 days under selection antibiotic; pick clones at days 14–21.",
            excerpt=_excerpt(desc, m.span()),
        )


def _lint_missing_controls(parsed: dict, steps: list[dict], validation: dict) -> Iterable[dict]:
    controls = [str(c).lower() for c in (validation.get("controls") or [])]
    domain = (parsed.get("domain") or "").lower()
    model_system = (parsed.get("model_system") or "").lower()

    proto_text = " ".join((s.get("description", "") or "") for s in steps).lower()

    uses_antibody_assay = bool(
        re.search(r"\b(IHC|IF|immunofluoresc|immunohistochem|western|flow cytometry|FACS)\b", proto_text, re.I)
        or _ANTIBODY_NAME_RE.search(proto_text)
    )
    if uses_antibody_assay and not any("isotype" in c for c in controls):
        yield _flag(
            "warning", "missing_control",
            "Antibody-based assay without an isotype control — non-specific binding will be indistinguishable from real signal.",
            location="validation: controls",
            suggested_fix="Add a matched-isotype control antibody (same host species, IgG class, concentration).",
        )

    uses_rt_qpcr = bool(re.search(r"\b(RT[- ]?qPCR|reverse[- ]transcript|cDNA synthesis)\b", proto_text, re.I))
    if uses_rt_qpcr and "no-rt" not in proto_text and not any("no-rt" in c or "no rt" in c for c in controls):
        yield _flag(
            "warning", "missing_control",
            "RT-qPCR without a no-RT control — genomic DNA contamination will inflate apparent transcript levels.",
            location="validation: controls",
            suggested_fix="Add a no-reverse-transcriptase control for every sample run on the qPCR plate.",
        )

    in_vivo = bool(re.search(r"\b(mice|rats?|animals?|in vivo|C57BL|BALB)\b", model_system + " " + proto_text, re.I))
    if in_vivo and not any("vehicle" in c for c in controls):
        yield _flag(
            "warning", "missing_control",
            "In vivo study without an explicit vehicle control — handling/injection stress will confound treatment effect.",
            location="validation: controls",
            suggested_fix="Add a vehicle (PBS, saline, or formulation diluent) control group with identical handling.",
        )

    elisa_in_proto = "elisa" in proto_text
    if elisa_in_proto and not any(("standard curve" in c) or ("positive" in c) for c in controls):
        yield _flag(
            "info", "missing_control",
            "ELISA mentioned but no standard curve / positive control noted in validation.controls.",
            location="validation: controls",
            suggested_fix="Include a recombinant standard for the standard curve and a positive serum / spiked sample.",
        )


def _lint_rrid(materials: list[dict]) -> Iterable[dict]:
    for m in materials:
        name = m.get("name", "") or ""
        notes = m.get("notes", "") or ""
        category = (m.get("category") or "").lower()
        if _ANTIBODY_NAME_RE.search(name) and not _RRID_AB_RE.search(notes):
            yield _flag(
                "info", "missing_rrid",
                f"Antibody '{name}' lacks an RRID — clone identity cannot be verified.",
                location=f"materials: {name}",
                suggested_fix="Look up RRID:AB_xxxxxx on antibodyregistry.org and add it to the notes column.",
            )
        if category == "cell_line" and not _RRID_CVCL_RE.search(notes):
            yield _flag(
                "info", "missing_rrid",
                f"Cell line '{name}' lacks a Cellosaurus RRID (CVCL_xxxx).",
                location=f"materials: {name}",
                suggested_fix="Add the Cellosaurus identifier (e.g. CVCL_0030 for HeLa) to the notes column.",
            )


def _lint_biosafety(parsed: dict, steps: list[dict], materials: list[dict]) -> Iterable[dict]:
    proto_text = " ".join((s.get("description", "") or "") for s in steps)
    materials_text = " ".join(m.get("name", "") or "" for m in materials)
    has_in_vivo = bool(re.search(r"\b(mice|rats?|animals?|in vivo)\b", proto_text + " " + materials_text, re.I))
    has_iacuc = "iacuc" in (proto_text + materials_text).lower()
    if has_in_vivo and not has_iacuc:
        yield _flag(
            "info", "missing_biosafety",
            "In vivo work but no IACUC protocol number referenced.",
            location="protocol",
            suggested_fix="Reference the approved IACUC protocol number (e.g. 'under IACUC #XX-YYYY').",
        )

    has_human_line = bool(_HUMAN_LINE_RE.search(materials_text + " " + proto_text))
    has_bsl = bool(re.search(r"\bBSL[- ]?2\b", proto_text + materials_text, re.I))
    if has_human_line and not has_bsl:
        yield _flag(
            "info", "missing_biosafety",
            "Human-derived cell line without an explicit BSL-2 statement.",
            location="protocol",
            suggested_fix="State 'All work performed at BSL-2 in a Class II BSC per institutional biosafety policy.'",
        )


def _lint_authentication(materials: list[dict], steps: list[dict]) -> Iterable[dict]:
    has_cell_line = any((m.get("category") or "").lower() == "cell_line" for m in materials)
    if not has_cell_line:
        return
    proto_text = " ".join((s.get("description", "") or "") for s in steps).lower()
    materials_text = " ".join((m.get("notes", "") or "") + " " + (m.get("name", "") or "") for m in materials).lower()
    blob = proto_text + " " + materials_text
    if "str" not in blob and "mycoplasma" not in blob:
        yield _flag(
            "info", "missing_authentication",
            "Cell lines used but no STR profile or mycoplasma test mentioned anywhere — required by ASN-0002 and most journals.",
            location="protocol",
            suggested_fix="Add 'STR-profiled within the last 12 months and mycoplasma-tested per ASN-0002' to the materials notes.",
        )


def _lint_stat_design(validation: dict) -> Iterable[dict]:
    rationale = (validation.get("sample_size_rationale") or "").strip()
    test = (validation.get("statistical_test") or "").strip()
    if not test:
        yield _flag(
            "error", "stat_design",
            "No statistical test specified in validation plan.",
            location="validation: statistical_test",
            suggested_fix="Pre-specify the test (e.g. 'two-tailed unpaired t-test, α=0.05, n=6/group').",
        )
    if not rationale or len(rationale) < 30:
        yield _flag(
            "warning", "stat_design",
            "Sample-size rationale is missing or too thin — power calculation should be explicit.",
            location="validation: sample_size_rationale",
            suggested_fix="Provide effect size, σ, α, β, and the resulting n (e.g. 'n=6/group powers 80% detection of a 15pp effect at α=0.05').",
        )
    elif not _HAS_NUMBER_RE.search(rationale):
        yield _flag(
            "info", "stat_design",
            "Sample-size rationale contains no numbers — power calculations need explicit α, β, effect size, σ, n.",
            location="validation: sample_size_rationale",
            suggested_fix="Quote concrete numbers: α=0.05, β=0.2, effect size = X, σ = Y → n = Z.",
        )


def lint_plan(parsed: dict, protocol_steps: list[dict],
              materials: list[dict], validation: dict) -> list[dict]:
    """Run all rules. Order is the natural reading order so the UI shows them sensibly."""
    parsed = parsed or {}
    protocol_steps = protocol_steps or []
    materials = materials or []
    validation = validation or {}

    flags: list[dict] = []
    flags.extend(_lint_centrifugation(protocol_steps))
    flags.extend(_lint_buffer_ph(protocol_steps))
    flags.extend(_lint_cell_density(parsed, protocol_steps))
    flags.extend(_lint_timing(protocol_steps))
    flags.extend(_lint_missing_controls(parsed, protocol_steps, validation))
    flags.extend(_lint_rrid(materials))
    flags.extend(_lint_biosafety(parsed, protocol_steps, materials))
    flags.extend(_lint_authentication(materials, protocol_steps))
    flags.extend(_lint_stat_design(validation))
    return flags
