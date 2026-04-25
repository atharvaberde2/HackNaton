"""
Assign source + evidence priors. Feeds the authority validator in aggregator.
"""

SOURCE_PRIORS = {
    "systematic_review": 1.0,
    "meta_analysis":     0.9,
    "major_body":        0.9,
    "primary_paper":     0.7,
    "government_doc":    0.7,
    "encyclopedia":      0.6,
    "news":              0.4,
    "blog":              0.2,
}

EVIDENCE_PRIORS = {"ASSERTION": 1.0, "CONDITIONAL": 0.3, "REPORTING": 0.0}

MAJOR_BODY_DOMAINS = {
    "who.int", "cdc.gov", "nih.gov", "cochrane.org",
    "iarc.fr", "fda.gov", "nhs.uk", "ema.europa.eu",
}


def detect_source_type(url: str, declared: str) -> str:
    if url and "/" in url:
        try:
            domain = url.split("/")[2].replace("www.", "")
        except IndexError:
            domain = ""
    else:
        domain = ""
    if any(d in domain for d in MAJOR_BODY_DOMAINS):
        return "major_body"
    return declared or "blog"


def score_chunk(url: str, declared_type: str, speech_type: str) -> dict:
    source_type = detect_source_type(url, declared_type)
    sp = SOURCE_PRIORS.get(source_type, 0.2)
    ep = EVIDENCE_PRIORS.get(speech_type, 0.0)
    return {
        "source_type":   source_type,
        "source_prior":  sp,
        "evidence_prior": ep,
        "weight":        sp * ep,
    }
