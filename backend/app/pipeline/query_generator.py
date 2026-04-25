"""
Generate three adversarial queries per sub-claim: neutral, supportive, refutative.

The supportive/refutative pair is the seed for two-sided retrieval.
"""
import os
import json
from openai import OpenAI

from app.logging_utils import log

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL = os.getenv("MODEL_NAME", "gpt-4o-mini")

QUERY_PROMPT = """You are generating search queries for evidence retrieval in a fact-checking pipeline.

Sub-claim: {sub_claim}

Generate exactly 3 search queries as JSON:
{{"neutral": "...", "supportive": "...", "refutative": "..."}}

Rules:

1. Stay faithful to the exact claim.
- Do NOT introduce a narrower disease, organ, mechanism, chemical, population, or outcome
  unless it already appears in the sub-claim.
- Example: if the claim says "coffee causes cancer", do NOT introduce "bladder cancer",
  "acrylamide", "liver cancer", or "pregnant women" unless already mentioned.

2. Use the language of scholarly and institutional evidence.
- Prefer terms such as:
  "meta-analysis", "systematic review", "cohort study", "case-control study",
  "randomized trial", "epidemiological evidence", "association", "risk", "incidence",
  "mortality", "carcinogenicity", "IARC", "WHO", "NIH", "Cochrane".
- Avoid rhetoric like:
  "myth", "debunked", "hoax", "fake", "conspiracy", "destroyed", "proved wrong".

3. Query roles:
- neutral:
  balanced overview query using standard domain terminology; good for authoritative reviews.
- supportive:
  the strongest plausible scholarly wording that would retrieve evidence FOR the claim.
  For causal claims, it may use terms like "increased risk", "positive association",
  "carcinogenicity", "causal link" — but only if faithful to the claim.
- refutative:
  the strongest plausible scholarly wording that would retrieve evidence AGAINST the claim.
  Use phrases common in papers and reviews, such as:
  "no association", "no increased risk", "inverse association", "null findings",
  "not associated with", "insufficient evidence", "not classified as carcinogenic".

4. Make the three queries distinct.
- Do not just paraphrase the same query.
- Each query should stress a different retrieval angle.

5. Output ONLY valid JSON. No markdown. No commentary.

Sub-claim: {sub_claim}
"""


def generate_queries(sub_claim: str) -> dict[str, str]:
    log("query", f"generating adversarial queries for: {sub_claim!r}")
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": QUERY_PROMPT.format(sub_claim=sub_claim)}],
        response_format={"type": "json_object"},
    )

    text = (response.choices[0].message.content or "").strip()

    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        log("query", "JSON parse failed — using fallback queries")
        result = {}
    out = {
        "neutral":    result.get("neutral", sub_claim),
        "supportive": result.get("supportive", sub_claim),
        "refutative": result.get("refutative", f"{sub_claim} debunked"),
    }
    log("query", f"neutral    : {out['neutral']!r}")
    log("query", f"supportive : {out['supportive']!r}")
    log("query", f"refutative : {out['refutative']!r}")
    return out
