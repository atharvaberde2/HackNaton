import re
import threading
from urllib.parse import urlparse, urlunparse
from sentence_transformers import CrossEncoder

from app.logging_utils import log

_model: CrossEncoder | None = None
_lock = threading.Lock()

CHUNK_SIZE = 300
TOP_K_PER_SIDE = 3


def get_model() -> CrossEncoder:
    global _model

    if _model is not None:
        return _model

    with _lock:
        if _model is None:
            log("rerank", "loading cross-encoder/ms-marco-MiniLM-L-6-v2 (first call)")
            _model = CrossEncoder(
                "cross-encoder/ms-marco-MiniLM-L-6-v2",
                device="cpu"
            )

    return _model


def canonicalize_url(url: str) -> str:
    if not url:
        return ""

    u = url.strip()
    u = u.replace("https://ncbi.nlm.nih.gov/pmc/", "https://pmc.ncbi.nlm.nih.gov/")
    u = u.replace("http://ncbi.nlm.nih.gov/pmc/", "https://pmc.ncbi.nlm.nih.gov/")
    u = u.replace("http://pmc.ncbi.nlm.nih.gov/", "https://pmc.ncbi.nlm.nih.gov/")

    parsed = urlparse(u)
    scheme = "https"
    netloc = parsed.netloc.lower().replace("www.", "")
    path = parsed.path.rstrip("/")

    return urlunparse((scheme, netloc, path, "", "", ""))

import re

def extract_doi_from_url(url: str) -> str:
    if not url:
        return ""

    url = url.lower()

    # direct doi.org links
    m = re.search(r"doi\.org/(10\.\d{4,9}/[^\s/?]+)", url)
    if m:
        return m.group(1)

    # Nature pattern: srep33711 → 10.1038/srep33711
    m = re.search(r"nature\.com/articles/(srep\d+)", url)
    if m:
        return f"10.1038/{m.group(1)}"

    return ""

def source_key(source: dict) -> str:
    # 1. DOI from explicit field
    doi = (source.get("doi") or "").strip().lower()
    if doi:
        return f"doi:{doi}"

    # 2. DOI inferred from URL
    url = source.get("url", "")
    doi_from_url = extract_doi_from_url(url)
    if doi_from_url:
        return f"doi:{doi_from_url}"

    # 3. PMCID
    pmcid = (source.get("pmcid") or "").strip().upper()
    if pmcid:
        return f"pmcid:{pmcid}"

    # 4. PMID
    pmid = str(source.get("pmid") or "").strip()
    if pmid:
        return f"pmid:{pmid}"

    # 5. fallback URL
    canonical = canonicalize_url(url)
    if canonical:
        return f"url:{canonical}"

    # 6. last fallback
    title = re.sub(r"\s+", " ", (source.get("title", "") or "").strip().lower())
    return f"title:{title}"

def directional_bonus(text: str, side: str) -> float:
    t = text.lower()

    support_hits = [
        "increased risk", "increase the risk", "increases the risk",
        "positive association", "higher risk", "elevated risk",
        "carcinogenic", "may cause", "causes",
        "associated with increased"
    ]

    refute_hits = [
        "little evidence that", "no evidence that",
        "no association", "not associated", "inverse association",
        "decreased risk", "reduced risk", "lower risk",
        "prevented", "protective", "not classifiable"
    ]

    has_support = any(x in t for x in support_hits)
    has_refute = any(x in t for x in refute_hits)

    if side == "SUPPORTS":
        if has_support and not has_refute:
            return 1.0
        if has_refute and not has_support:
            return -2.0

    if side == "REFUTES":
        if has_refute and not has_support:
            return 1.0
        if has_support and not has_refute:
            return -2.0

    return 0.0


def chunk_text(text: str) -> list[str]:
    sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks, current = [], ""

    for s in sentences:
        if len(current) + len(s) > CHUNK_SIZE and current:
            chunks.append(current.strip())
            current = s
        else:
            current += " " + s

    if current.strip():
        chunks.append(current.strip())

    return chunks

def is_metadata_or_boilerplate_chunk(text: str) -> bool:
    t = (text or "").lower()

    markers = [
        "author information",
        "article notes",
        "copyright and license",
        "copyright information",
        "state key laboratory",
        "received ",
        "accepted ",
        "collection date",
        "creative commons",
        "full text links",
        "display options",
        "save email",
        "send to",
        "cite",
        "doi:",
    ]

    return any(m in t for m in markers)

def is_title_like_chunk(text: str) -> bool:
    t = (text or "").strip()
    low = t.lower()

    if not t:
        return True

    # Very short chunks usually do not contain evidential content.
    if len(t) < 60:
        return True

    # Common web/PubMed/PMC title/header fragments.
    title_markers = [
        " - pubmed",
        " - pmc",
        " | bmj",
        " | bmc",
        " | nature",
        " | springer",
        "clipboard, search history",
        "save email",
        "display options",
        "full text links",
        "cite display options",
        "skip to main content",
        "download pdf",
        "subjects - risk factors",
        "scientific reports",
        "## abstract"
    ]

    if any(m in low for m in title_markers):
        return True

    # Looks like an article title but not evidence.
    if len(t) < 220 and any(m in low for m in [
        "systematic review",
        "meta-analysis",
        "umbrella review",
        "prospective cohort study",
    ]) and not any(v in low for v in [
        "found", "showed", "associated", "increased", "decreased",
        "reduced", "inverse", "not associated", "no association",
        "concluded", "suggest"
    ]):
        return True

    return False

def log_candidate_chunks(source: dict, chunks: list[str]):
    url = source.get("url", "")
    title = source.get("title", "")

    log("chunk_dump", f"SOURCE url={url} | title={title!r} | chunks={len(chunks)}")

    for i, chunk in enumerate(chunks, 1):
        preview = chunk.replace("\n", " ")[:500]
        log("chunk_dump", f"  chunk[{i}] len={len(chunk)} text={preview!r}")

def is_method_only_chunk(text: str) -> bool:
    t = (text or "").lower()

    method_markers = [
        "we carried out",
        "we conducted",
        "we searched",
        "we summarized",
        "we calculated",
        "we performed",
        "we included",
        "using stata",
        "random-effects model",
        "fixed-effects model",
        "confidence intervals",
        "publication bias",
        "dose-analysis",
        "meta-regressions",
        "study-specific incremental estimates",
        "comprehensive systematic search",
        "systematic search was performed",
        "investigating the association",
        "determine the risk",
        "results:",
        "### results"   
    ]

    result_markers = [
        "increased risk",
        "decreased risk",
        "reduced risk",
        "lower risk",
        "higher risk",
        "inverse association",
        "positive association",
        "no association",
        "not associated",
        "significant association",
        "no significant association",
        "protective",
        "carcinogenic",
    ]

    has_method = any(m in t for m in method_markers)
    has_result = any(r in t for r in result_markers)

    return has_method and not has_result

def rerank_side(sub_claim: str, sources: list[dict], top_k: int = TOP_K_PER_SIDE) -> list[dict]:
    """
    Rerank ONE side. Preserves the `_stance` tag that came from retrieval.
    Never pass a mixed list.

    Keeps at most one final chunk per paper/source identity.
    """
    all_chunks: list[dict] = []
    side = (sources[0].get("_stance") or "").upper() if sources else ""

    for source in sources:
        text = (
            source.get("abstract")
            or source.get("tldr")
            or source.get("content")
            or source.get("title")
            or ""
        )

        if not text:
            continue

        chunks = chunk_text(text)

        # TEMP DEBUG: show every chunk the reranker can access
        log_candidate_chunks(source, chunks)

        key = source_key(source)

        for chunk in chunk_text(text):
            if is_title_like_chunk(chunk):
                log("rerank", f"skipping TITLE chunk: {chunk[:120]!r}")
                continue

            if is_metadata_or_boilerplate_chunk(chunk):
                log("rerank", f"skipping BOILERPLATE chunk: {chunk[:120]!r}")
                continue

            if is_method_only_chunk(chunk):
                log("rerank", f"skipping METHOD chunk: {chunk[:120]!r}")
                continue

            all_chunks.append({
                **source,
                "_source_key": key,
                "_canonical_url": canonicalize_url(source.get("url", "")),
                "chunk_text": chunk,
            })

    if not all_chunks:
        log("rerank", f"no chunkable text in {len(sources)} sources — 0 chunks")
        return []

    model = get_model()
    pairs = [(sub_claim, c["chunk_text"]) for c in all_chunks]

    scores = model.predict(
        pairs,
        batch_size=16,
        show_progress_bar=False
    )

    scored = []

    for score, chunk in zip(scores, all_chunks):
        adjusted = float(score)

        adjusted += directional_bonus(chunk["chunk_text"], side)

        chunk["_rerank_score"] = float(score)
        chunk["_adjusted_score"] = adjusted

        scored.append((adjusted, chunk))

    ranked = sorted(scored, key=lambda x: x[0], reverse=True)

    top = []
    seen_sources = set()

    for adjusted_score, chunk in ranked:
        key = chunk.get("_source_key", "")
        if key in seen_sources:
            continue

        seen_sources.add(key)
        top.append(chunk)

        if len(top) >= top_k:
            break

    log("rerank", f"{len(all_chunks)} chunks → top {len(top)} unique-source chunks")
    return top