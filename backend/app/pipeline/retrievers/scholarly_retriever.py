"""
Two-sided scholarly retrieval.

Both sides (supportive / refutative) fire in parallel via asyncio.gather.
Each side's internal fan-out (OpenAlex + Semantic Scholar + optional PubMed)
also fires concurrently. Asymmetry in yield is preserved — never padded.

Emits scholarly identifiers when available:
- doi
- pmid
- pmcid
"""
import os
import re
import httpx
import asyncio

from app.logging_utils import log

OPENALEX_BASE = "https://api.openalex.org"
S2_BASE = "https://api.semanticscholar.org/graph/v1"
PUBMED_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
MAX_PER_SIDE = 6

HEALTH_TERMS = {
    "cancer", "disease", "drug", "treatment", "medication", "covid",
    "virus", "vaccine", "diabetes", "heart", "obesity", "diet",
    "smoking", "alcohol",
}

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "than", "that", "this",
    "is", "are", "was", "were", "be", "being", "been", "to", "of", "in", "on",
    "for", "with", "by", "as", "at", "from", "into", "about", "does", "do",
    "did", "can", "could", "should", "would", "may", "might", "will", "shall",
    "it", "its", "their", "his", "her", "they", "them", "you", "your",
    "what", "which", "who", "whom", "when", "where", "why", "how",
    "risk", "association", "associated", "study", "studies", "review",
    "systematic", "meta", "analysis", "cohort", "prospective", "evidence"
}

async def _fetch_pmc_full_text(pmcid: str) -> str:
    if not pmcid:
        return ""

    pmcid_num = pmcid.upper().replace("PMC", "")

    async with httpx.AsyncClient() as c:
        try:
            r = await c.get(
                f"{PUBMED_BASE}/efetch.fcgi",
                params={
                    "db": "pmc",
                    "id": pmcid_num,
                    "retmode": "xml",
                },
                timeout=15,
            )
            if r.status_code != 200:
                return ""

            xml = r.text

            # crude but useful text extraction
            text = re.sub(r"<[^>]+>", " ", xml)
            text = re.sub(r"\s+", " ", text).strip()

            return text[:12000]  # cap so reranker does not explode
        except Exception:
            return ""

def _deinvert_abstract(inv: dict | None) -> str:
    if not inv:
        return ""

    positions = []
    for word, locs in inv.items():
        for pos in locs:
            positions.append((pos, word))

    positions.sort()
    return " ".join(word for _, word in positions)

def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()

def _tokenize(text: str) -> list[str]:
    return [
        t for t in re.findall(r"[a-z0-9]+", _normalize_text(text))
        if t not in STOPWORDS and len(t) >= 4
    ]

def _extract_phrases(claim: str) -> list[str]:
    words = _tokenize(claim)
    phrases = []
    for n in (4, 3, 2):
        for i in range(len(words) - n + 1):
            phrases.append(" ".join(words[i:i+n]))
    seen = set()
    out = []
    for p in phrases:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out[:10]

def _main_anchor_terms(claim: str) -> list[str]:
    toks = _tokenize(claim)
    phrases = _extract_phrases(claim)

    out = []
    if phrases:
        out.append(phrases[0])
    if toks:
        out.append(toks[0])
    if len(toks) > 1:
        out.append(toks[1])

    seen = set()
    final = []
    for x in out:
        if x and x not in seen:
            seen.add(x)
            final.append(x)
    return final

def _relevance_score(item: dict, claim: str) -> float:
    hay = _normalize_text(" ".join([
        item.get("title", ""),
        item.get("abstract", ""),
        item.get("tldr", ""),
    ]))

    claim_toks = _tokenize(claim)
    claim_phrases = _extract_phrases(claim)
    anchors = _main_anchor_terms(claim)

    score = 0.0

    for p in claim_phrases[:6]:
        if p in hay:
            score += 2.0

    overlap = sum(1 for t in set(claim_toks) if t in hay)
    score += min(overlap, 6) * 0.5

    for a in anchors:
        if a in hay:
            score += 1.5

    return score

def _looks_relevant(item: dict, claim: str, threshold: float = 2.0) -> bool:
    hay = _normalize_text(" ".join([
        item.get("title", ""),
        item.get("abstract", ""),
        item.get("tldr", ""),
    ]))

    claim_toks = list(dict.fromkeys(_tokenize(claim)))
    anchors = _main_anchor_terms(claim)

    anchor_hits = sum(1 for a in anchors if a and a in hay)
    token_hits = sum(1 for t in claim_toks if t in hay)

    # Require at least:
    # - one anchor hit
    # - and at least two meaningful claim-token hits
    if anchor_hits < 1 or token_hits < 1:
        return False

    return _relevance_score(item, claim) >= threshold

def is_health_claim(sub_claim: str) -> bool:
    return any(t in sub_claim.lower() for t in HEALTH_TERMS)


def map_oa_type(oa_type: str) -> str:
    return {
        "review": "systematic_review",
        "meta-analysis": "meta_analysis",
        "article": "primary_paper",
        "journal-article": "primary_paper",
    }.get(oa_type, "primary_paper")


def _norm_doi(doi: str | None) -> str:
    if not doi:
        return ""
    doi = doi.strip()
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi, flags=re.I)
    return doi.lower().strip()


def _id_key(item: dict) -> str:
    doi = _norm_doi(item.get("doi"))
    if doi:
        return f"doi:{doi}"

    pmcid = (item.get("pmcid") or "").strip().upper()
    if pmcid:
        return f"pmcid:{pmcid}"

    pmid = (item.get("pmid") or "").strip()
    if pmid:
        return f"pmid:{pmid}"

    url = (item.get("url") or "").strip()
    if url:
        return f"url:{url}"

    title = (item.get("title") or "").strip().lower()
    source_type = (item.get("source_type") or "").strip().lower()
    return f"title:{title}|type:{source_type}"

def _pmcid_from_url(url: str) -> str:
    m = re.search(r"/articles/(PMC\d+)", url or "", re.I)
    return m.group(1).upper() if m else ""

async def _fetch_openalex(query: str) -> list[dict]:
    async with httpx.AsyncClient() as c:
        try:
            r = await c.get(
                f"{OPENALEX_BASE}/works",
                params={
                    "search": query,
                    "per-page": MAX_PER_SIDE,
                    "select": "id,title,abstract_inverted_index,publication_year,type,doi,ids",
                    "mailto": os.environ.get("OPENALEX_EMAIL", "app@sourcechain.io"),
                },
                timeout=10,
            )

            if r.status_code != 200:
                return []

            out = []

            for w in r.json().get("results", []):
                doi = _norm_doi(w.get("doi"))
                ids = w.get("ids") or {}
                abstract = _deinvert_abstract(w.get("abstract_inverted_index"))

                pmid = ""
                pmid_url = ids.get("pmid") or ""
                m = re.search(r"/pubmed/(\d+)$", pmid_url)
                if m:
                    pmid = m.group(1)

                pmcid = ""
                pmcid_url = ids.get("pmcid") or ""
                m = re.search(r"/PMC(\d+)$", pmcid_url, re.I)
                if m:
                    pmcid = f"PMC{m.group(1)}"

                out.append({
                    "title": w.get("title", ""),
                    "url": f"https://doi.org/{doi}" if doi else "",
                    "source_type": map_oa_type(w.get("type", "")),
                    "year": w.get("publication_year"),
                    "doi": doi,
                    "pmid": pmid,
                    "pmcid": pmcid,
                    "abstract": abstract,
                    "content": abstract,
                })

            return out

        except Exception as e:
            log("scholarly", f"OpenAlex error: {type(e).__name__}: {e}")
            return []

async def _fetch_semantic_scholar(query: str) -> list[dict]:
    async with httpx.AsyncClient() as c:
        try:
            r = await c.get(
                f"{S2_BASE}/paper/search",
                params={
                    "query": query,
                    "limit": MAX_PER_SIDE,
                    "fields": "title,abstract,year,tldr,externalIds",
                },
                timeout=10,
            )
            if r.status_code != 200:
                return []

            out = []
            for p in r.json().get("data", []):
                external = p.get("externalIds") or {}
                doi = _norm_doi(external.get("DOI"))
                pmid = str(external.get("PubMed") or external.get("PMID") or "").strip()
                pmcid = str(external.get("PubMedCentral") or external.get("PMCID") or "").strip().upper()

                out.append({
                    "title": p.get("title", ""),
                    "url": f"https://doi.org/{doi}" if doi else "",
                    "source_type": "primary_paper",
                    "abstract": p.get("abstract", "") or "",
                    "tldr": (p.get("tldr") or {}).get("text", "") if p.get("tldr") else "",
                    "doi": doi,
                    "pmid": pmid,
                    "pmcid": pmcid,
                })
            return out
        except Exception:
            return []

async def _fetch_pubmed_abstract(pmid: str) -> str:
    if not pmid:
        return ""

    async with httpx.AsyncClient() as c:
        try:
            r = await c.get(
                f"{PUBMED_BASE}/efetch.fcgi",
                params={
                    "db": "pubmed",
                    "id": pmid,
                    "retmode": "xml",
                },
                timeout=15,
            )

            if r.status_code != 200:
                return ""

            parts = re.findall(
                r"<AbstractText[^>]*>(.*?)</AbstractText>",
                r.text,
                flags=re.DOTALL,
            )

            text = " ".join(
                re.sub(r"<[^>]+>", " ", p)
                for p in parts
            )

            return re.sub(r"\s+", " ", text).strip()

        except Exception as e:
            log("scholarly", f"PubMed abstract fetch error for {pmid}: {type(e).__name__}: {e}")
            return ""

async def _fetch_pubmed(query: str) -> list[dict]:
    async with httpx.AsyncClient() as c:
        try:
            sr = await c.get(
                f"{PUBMED_BASE}/esearch.fcgi",
                params={"db": "pubmed", "term": query, "retmax": MAX_PER_SIDE, "retmode": "json"},
                timeout=10,
            )
            ids = sr.json().get("esearchresult", {}).get("idlist", [])
            if not ids:
                return []

            fr = await c.get(
                f"{PUBMED_BASE}/esummary.fcgi",
                params={"db": "pubmed", "id": ",".join(ids), "retmode": "json"},
                timeout=10,
            )
            docs = fr.json().get("result", {})

            out = []
            for pmid in ids:
                if pmid not in docs:
                    continue
                doc = docs[pmid]
                article_ids = doc.get("articleids") or []

                doi = ""
                pmcid = ""
                for a in article_ids:
                    idtype = (a.get("idtype") or "").lower()
                    value = (a.get("value") or "").strip()
                    if idtype == "doi":
                        doi = _norm_doi(value)
                    elif idtype == "pmc":
                        pmcid = value.upper()

                abstract = await _fetch_pubmed_abstract(str(pmid))

                full_text = ""
                if pmcid:
                    full_text = await _fetch_pmc_full_text(pmcid)

                content = full_text or abstract

                url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
                out.append({
                    "title": doc.get("title", ""),
                    "url": url,
                    "source_type": "primary_paper",
                    "doi": doi,
                    "pmid": str(pmid),
                    "pmcid": pmcid,
                    "content": content,
                    "abstract": abstract or full_text,
                })
            return out
        except Exception:
            return []


async def _fetch_one_side(query: str, stance: str, health: bool, sub_claim: str) -> list[dict]:
    tasks = [_fetch_openalex(query), _fetch_semantic_scholar(query)]
    source_names = ["openalex", "semantic_scholar"]
    if health:
        tasks.append(_fetch_pubmed(query))
        source_names.append("pubmed")

    results = await asyncio.gather(*tasks, return_exceptions=True)

    per_source = []
    combined: list[dict] = []
    seen: set[str] = set()
    filtered_irrelevant = 0

    for name, r in zip(source_names, results):
        if not isinstance(r, list):
            per_source.append(f"{name}=err")
            continue

        per_source.append(f"{name}={len(r)}")

        for item in r:
            # Improve URL when PubMed gives PMCID but DOI is absent
            if not item.get("url") and item.get("pmcid"):
                item["url"] = f"https://pmc.ncbi.nlm.nih.gov/articles/{item['pmcid']}/"

            if not _looks_relevant(item, sub_claim):
                filtered_irrelevant += 1
                continue

            key = _id_key(item)
            if key in seen:
                continue

            seen.add(key)
            item["_stance"] = stance
            item["_scholarly_key"] = key
            combined.append(item)

    final = combined[:MAX_PER_SIDE]
    log(
        "scholarly",
        f"{stance}: {' '.join(per_source)} filtered_irrelevant={filtered_irrelevant} "
        f"→ deduped/capped {len(final)}"
    )
    return final

async def retrieve_scholarly_both_sides(queries: dict[str, str], sub_claim: str) -> dict[str, list[dict]]:
    health = is_health_claim(sub_claim)
    log("scholarly", f"health-claim={health}  sup='{queries['supportive']}' | ref='{queries['refutative']}'")
    supportive_results, refutative_results = await asyncio.gather(
        _fetch_one_side(queries["supportive"], stance="SUPPORTS", health=health, sub_claim=sub_claim),
        _fetch_one_side(queries["refutative"], stance="REFUTES", health=health, sub_claim=sub_claim),
    )
    log("scholarly", f"yield → supportive={len(supportive_results)}  refutative={len(refutative_results)}")
    return {
        "supportive": supportive_results,
        "refutative": refutative_results,
    }