import json
import os
import re
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL = os.getenv("MODEL_NAME", "gpt-4o-mini")

VALID_LABELS = {"ASSERTION", "REPORTING", "CONDITIONAL"}

REPORTING_PATTERNS = [
    r"\baccording to\b",
    r"\bscientists say\b",
    r"\bresearchers say\b",
    r"\bthe authors say\b",
    r"\bthe study claims\b",
    r"\bthe report says\b",
    r"\bexperts say\b",
    r"\bit was reported that\b",
]

CONDITIONAL_PATTERNS = [
    r"\bit is unclear whether\b",
    r"\bevidence is mixed\b",
    r"\bno consensus exists\b",
    r"\bmore research is needed\b",
    r"\bremains uncertain\b",
    r"\bcannot be determined\b",
]

BATCH_FILTER_PROMPT = """Classify each chunk as exactly one of:
ASSERTION, REPORTING, CONDITIONAL

Rules:
- ASSERTION: the source itself states a claim, result, conclusion, title-level proposition, or finding.
  This includes first-person scientific writing like "we conducted", "we found", "we conclude".
  This includes hedged direct claims like "may cause" or "is associated with".
- REPORTING: the text mainly relays what another source/person said.
- CONDITIONAL: the text explicitly emphasizes uncertainty or unresolved debate.

Important:
- "We carried out a meta-analysis..." is ASSERTION.
- A paper title is ASSERTION.
- Do not infer stance. Only classify speech type.

Return ONLY valid JSON:
{{"labels": [
  {{"index": 0, "label": "ASSERTION"}},
  {{"index": 1, "label": "REPORTING"}}
]}}

Chunks:
{chunks}
"""

def rule_classify(text: str) -> str | None:
    t = (text or "").strip().lower()

    if not t:
        return "CONDITIONAL"

    if re.search(r"\bwe (carried out|conducted|performed|examined|investigated|found|observed|concluded)\b", t):
        return "ASSERTION"

    # Titles with a relation usually function as assertions in your pipeline
    if "\n" not in t and len(t) < 220 and re.search(r"\b(risk|association|meta-analysis|systematic review|consumption)\b", t):
        return "ASSERTION"

    for pat in REPORTING_PATTERNS:
        if re.search(pat, t):
            return "REPORTING"

    for pat in CONDITIONAL_PATTERNS:
        if re.search(pat, t):
            return "CONDITIONAL"

    return None

def classify_chunks(texts: list[str]) -> list[str]:
    if not texts:
        return []

    results = [None] * len(texts)
    unresolved = []

    for i, text in enumerate(texts):
        label = rule_classify(text)
        if label is None:
            unresolved.append((i, text))
        else:
            results[i] = label

    if not unresolved:
        return [r if r in VALID_LABELS else "ASSERTION" for r in results]

    payload = "\n\n".join(
        f"INDEX {i}:\n{text[:500]}"
        for i, text in unresolved
    )

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": BATCH_FILTER_PROMPT.format(chunks=payload)}],
            response_format={"type": "json_object"},
        )
        raw = (response.choices[0].message.content or "").strip().replace("```json", "").replace("```", "").strip()
        data = json.loads(raw)
        items = data.get("labels", [])

        inferred = {}
        for item in items:
            idx = int(item["index"])
            label = str(item["label"]).upper().strip()
            if label in VALID_LABELS:
                inferred[idx] = label

        for i, _ in unresolved:
            results[i] = inferred.get(i, "ASSERTION")

    except Exception:
        for i, _ in unresolved:
            results[i] = "ASSERTION"

    return [r if r in VALID_LABELS else "ASSERTION" for r in results]