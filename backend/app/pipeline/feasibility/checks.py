"""Feasibility checks engine.

Parallel adversarial probes against authoritative sources to surface dead-end
dependencies BEFORE planning spend. Returns red/yellow/green verdicts.

Sources:
  - cellosaurus       — cell line authentication (https://web.expasy.org/cellosaurus/)
  - openalex          — publication retraction status (filter=doi:...)
  - addgene           — plasmid availability
  - jax               — Jackson Labs strain availability
  - antibody_registry — RRID-keyed antibody validation
  - atcc_status       — ATCC catalog reachability

Every check is best-effort: any error → 'unknown' verdict; never crash.
"""
import asyncio
import re
from typing import Optional

import httpx

from app.logging_utils import log

_TIMEOUT_S = 8.0
_BROWSER = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
    ),
    "Accept": "application/json,text/html;q=0.9,*/*;q=0.8",
}

_RRID_AB_RE = re.compile(r"RRID\s*:\s*(AB[_-]?\d+)", re.I)
_DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"<>]+")
_ADDGENE_NUM_RE = re.compile(r"^\d+$")
_JAX_ID_RE = re.compile(r"\bJAX[:\s]*(\d{4,7})\b|\bstrain[:\s]*(\d{4,7})\b", re.I)


def _flag(verdict: str, source: str, target: str, message: str,
          detail_url: str = "", blocking: bool = False) -> dict:
    return {
        "verdict": verdict,
        "source": source,
        "target": target,
        "message": message,
        "detail_url": detail_url,
        "blocking": blocking,
    }


# ─────────── Cellosaurus ───────────

async def _check_cellosaurus(client: httpx.AsyncClient, name: str) -> dict:
    try:
        r = await client.get(
            "https://web.expasy.org/cellosaurus/api/search/cell-line",
            params={"text": name, "format": "json", "limit": 1},
            headers=_BROWSER, timeout=_TIMEOUT_S,
        )
        if r.status_code != 200:
            return _flag("unknown", "cellosaurus", name,
                         f"Cellosaurus search returned HTTP {r.status_code}.")
        data = r.json() if "json" in r.headers.get("content-type", "").lower() else None
        # The API can also return plain text. Try a couple of shapes.
        hits = []
        if isinstance(data, dict):
            hits = data.get("Cellosaurus", {}).get("cell-line-list", []) or data.get("cell-line", []) or []
        if hits:
            cvcl = ""
            try:
                first = hits[0]
                ax = first.get("accession-list", {}).get("accession", [])
                if isinstance(ax, list) and ax:
                    cvcl = ax[0].get("value", "") or ""
                elif isinstance(ax, dict):
                    cvcl = ax.get("value", "") or ""
            except Exception:
                cvcl = ""
            return _flag("green", "cellosaurus", name,
                         f"Found Cellosaurus record{(' ' + cvcl) if cvcl else ''} — STR-authenticated identity available.",
                         detail_url=f"https://web.expasy.org/cellosaurus/{cvcl}" if cvcl else "")
        return _flag("yellow", "cellosaurus", name,
                     "No Cellosaurus record matched — confirm cell-line provenance and add CVCL identifier.",
                     detail_url=f"https://web.expasy.org/cellosaurus/?input={name}")
    except Exception as e:
        log("feasibility", f"cellosaurus error for {name!r}: {type(e).__name__}: {e}")
        return _flag("unknown", "cellosaurus", name,
                     "Could not reach Cellosaurus to verify cell line.")


# ─────────── OpenAlex retraction check ───────────

async def _check_openalex_retraction(client: httpx.AsyncClient, doi: str, ref_title: str) -> dict:
    try:
        r = await client.get(
            f"https://api.openalex.org/works/doi:{doi}",
            headers=_BROWSER, timeout=_TIMEOUT_S,
        )
        target = ref_title or doi
        if r.status_code == 404:
            return _flag("yellow", "openalex_retraction", target,
                         "Could not verify publication status via OpenAlex.",
                         detail_url=f"https://api.openalex.org/works/doi:{doi}")
        if r.status_code != 200:
            return _flag("unknown", "openalex_retraction", target,
                         f"OpenAlex returned HTTP {r.status_code}.")
        data = r.json()
        if data.get("is_retracted"):
            return _flag("red", "openalex_retraction", target,
                         "RETRACTED publication — do not cite this protocol reference.",
                         detail_url=data.get("id", "") or "",
                         blocking=True)
        return _flag("green", "openalex_retraction", target,
                     "Publication is in good standing (not retracted per OpenAlex).",
                     detail_url=data.get("id", "") or "")
    except Exception as e:
        log("feasibility", f"openalex error for {doi!r}: {type(e).__name__}: {e}")
        return _flag("unknown", "openalex_retraction", ref_title or doi,
                     "Could not query OpenAlex.")


# ─────────── Addgene ───────────

async def _check_addgene(client: httpx.AsyncClient, name: str, plasmid_id: str) -> dict:
    url = f"https://www.addgene.org/{plasmid_id}/"
    try:
        r = await client.get(url, headers=_BROWSER, timeout=_TIMEOUT_S, follow_redirects=True)
        if r.status_code == 200 and "addgene" in (r.text or "").lower():
            return _flag("green", "addgene", name,
                         f"Addgene plasmid #{plasmid_id} reachable.",
                         detail_url=url)
        return _flag("yellow", "addgene", name,
                     f"Addgene #{plasmid_id} not reachable (HTTP {r.status_code}).",
                     detail_url=url)
    except Exception as e:
        log("feasibility", f"addgene error for {plasmid_id!r}: {type(e).__name__}: {e}")
        return _flag("unknown", "addgene", name, "Could not reach Addgene.")


# ─────────── JAX ───────────

async def _check_jax(client: httpx.AsyncClient, name: str, strain_id: str) -> dict:
    url = f"https://www.jax.org/strain/{strain_id}"
    try:
        r = await client.get(url, headers=_BROWSER, timeout=_TIMEOUT_S, follow_redirects=True)
        if r.status_code == 200:
            return _flag("green", "jax", name,
                         f"JAX strain #{strain_id} reachable.", detail_url=url)
        return _flag("yellow", "jax", name,
                     f"JAX strain #{strain_id} returned HTTP {r.status_code}.", detail_url=url)
    except Exception as e:
        log("feasibility", f"jax error for {strain_id!r}: {type(e).__name__}: {e}")
        return _flag("unknown", "jax", name, "Could not reach JAX.")


# ─────────── Antibody Registry ───────────

async def _check_antibody_registry(client: httpx.AsyncClient, name: str, rrid: str) -> dict:
    url = f"https://antibodyregistry.org/api/antibodies/{rrid}"
    try:
        r = await client.get(url, headers=_BROWSER, timeout=_TIMEOUT_S)
        if r.status_code == 200 and r.text.strip().startswith("{"):
            return _flag("green", "antibody_registry", name,
                         f"Antibody RRID {rrid} validated in the Antibody Registry.",
                         detail_url=f"https://antibodyregistry.org/{rrid}")
        return _flag("yellow", "antibody_registry", name,
                     f"Antibody RRID {rrid} not found in the Antibody Registry.",
                     detail_url=f"https://antibodyregistry.org/{rrid}")
    except Exception as e:
        log("feasibility", f"antibody_registry error for {rrid!r}: {type(e).__name__}: {e}")
        return _flag("unknown", "antibody_registry", name, "Could not reach Antibody Registry.")


# ─────────── ATCC catalog status (head request) ───────────

async def _check_atcc_status(client: httpx.AsyncClient, name: str, url: str) -> dict:
    try:
        r = await client.get(url, headers=_BROWSER, timeout=_TIMEOUT_S, follow_redirects=True)
        if r.status_code != 200:
            return _flag("yellow", "atcc_status", name,
                         f"ATCC product page returned HTTP {r.status_code}.", detail_url=url)
        text = (r.text or "").lower()
        if "discontinued" in text or "withdrawn" in text or "no longer available" in text:
            return _flag("red", "atcc_status", name,
                         "ATCC catalog flags this item as discontinued / withdrawn.",
                         detail_url=url, blocking=True)
        return _flag("green", "atcc_status", name,
                     "ATCC product page reachable; no discontinued flag.",
                     detail_url=url)
    except Exception as e:
        log("feasibility", f"atcc_status error for {name!r}: {type(e).__name__}: {e}")
        return _flag("unknown", "atcc_status", name, "Could not reach ATCC.")


# ─────────── Orchestrator ───────────

async def run_feasibility_checks(parsed: dict, materials: list[dict],
                                 protocol_refs: list[dict]) -> list[dict]:
    log("feasibility", f"running checks: materials={len(materials)} refs={len(protocol_refs)}")

    sem = asyncio.Semaphore(8)
    flags: list[dict] = []

    async def _bounded(coro):
        async with sem:
            return await coro

    async with httpx.AsyncClient() as client:
        tasks: list = []

        # ── Cell lines, antibodies, organisms, plasmids
        for m in materials or []:
            category = (m.get("category") or "").lower()
            name = (m.get("name") or "").strip()
            if not name:
                continue
            notes = m.get("notes") or ""
            supplier = (m.get("supplier") or "").strip()
            cat_no = (m.get("catalog_number") or "").strip()
            url = (m.get("supplier_search_url") or "").strip()

            if category == "cell_line":
                # Discontinued check shortcut
                if any(k in notes.lower() for k in ("discontinued", "withdrawn")):
                    flags.append(_flag("red", "atcc_status", name,
                                       "Material notes flag this cell line as discontinued / withdrawn.",
                                       blocking=True))
                else:
                    tasks.append(_bounded(_check_cellosaurus(client, name)))
                if supplier == "ATCC" and "atcc.org/products/" in url:
                    tasks.append(_bounded(_check_atcc_status(client, name, url)))

            ab_rrid_match = _RRID_AB_RE.search(notes)
            if name.lower().startswith("anti-") or "antibody" in category:
                if ab_rrid_match:
                    tasks.append(_bounded(_check_antibody_registry(client, name, ab_rrid_match.group(1))))
                else:
                    flags.append(_flag("yellow", "antibody_registry", name,
                                       "No RRID — antibody validation cannot be verified.",
                                       detail_url="https://antibodyregistry.org/search"))

            if supplier == "Addgene" and _ADDGENE_NUM_RE.match(cat_no):
                tasks.append(_bounded(_check_addgene(client, name, cat_no)))

            if supplier == "JAX" or "jax:" in notes.lower() or "jackson" in supplier.lower():
                jm = _JAX_ID_RE.search(notes + " " + cat_no)
                if jm:
                    sid = jm.group(1) or jm.group(2)
                    tasks.append(_bounded(_check_jax(client, name, sid)))

        # ── Protocol references: retraction status via OpenAlex DOI lookup
        for ref in protocol_refs or []:
            doi = (ref.get("doi") or "").strip()
            if not doi:
                m = _DOI_RE.search((ref.get("url") or "") + " " + (ref.get("title") or ""))
                if m:
                    doi = m.group(0)
            if not doi:
                continue
            tasks.append(_bounded(_check_openalex_retraction(client, doi, ref.get("title", ""))))

        # Cap network spend
        if len(tasks) > 20:
            log("feasibility", f"capping {len(tasks)} tasks at 20")
            tasks = tasks[:20]

        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for r in results:
                if isinstance(r, dict):
                    flags.append(r)
                elif isinstance(r, Exception):
                    log("feasibility", f"task crashed: {type(r).__name__}: {r}")

    # Summary
    g = sum(1 for f in flags if f["verdict"] == "green")
    y = sum(1 for f in flags if f["verdict"] == "yellow")
    red = sum(1 for f in flags if f["verdict"] == "red")
    total = len(flags)
    summary_msg = f"{g} green · {y} yellow · {red} red across {total} checks"
    summary_verdict = "red" if red else ("yellow" if y else ("green" if g else "unknown"))
    flags.insert(0, _flag(summary_verdict, "other", "overall", summary_msg))

    log("feasibility", f"→ {summary_msg}")
    return flags
