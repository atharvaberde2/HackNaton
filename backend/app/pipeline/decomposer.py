"""
Decompose a claim into 2–3 atomic, *interrogative* sub-claims.

Every sub-claim must be:
  - a declarative assertion (questions get rewritten),
  - directly about the original claim's core assertion (not a definition of its nouns),
  - something a reasonable person could disagree with after seeing evidence,
  - a distinct ANGLE of attack on the claim (different aspect / dimension).
"""
import os
import json
from openai import OpenAI

from app.logging_utils import log

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL = os.getenv("MODEL_NAME", "gpt-4o-mini")

DECOMPOSE_PROMPT = """You are preparing a claim for rigorous fact-checking. Your job is to turn the input into 2–3 atomic sub-claims that an evidence-based investigation can actually test from DIFFERENT ANGLES.

INPUT CLAIM: {claim}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
RULES — follow in order:

1. CONVERT QUESTIONS TO ASSERTIONS.
   If the claim is phrased as a question ("Does X cause Y?", "Is X safe?"),
   treat it as the declarative assertion it is really asking about.

2. PRODUCE 2–3 SUB-CLAIMS THAT ATTACK DIFFERENT ANGLES.
   Each sub-claim should stress-test the original claim from a DIFFERENT dimension.
   Useful angles (pick the ones that fit the claim):
     - magnitude       — "X is among the HIGHEST sources of Y"
     - mechanism       — "X causes Y through biological pathway Z"
     - bioavailability / effectiveness — "The Y in X is well absorbed / effective"
     - comparison      — "X delivers more Y than common alternatives"
     - dose / exposure — "Typical servings of X provide meaningful Y"
     - population      — "Effect holds in general adult population"
     - authority       — "Major health bodies classify X as Y"
     - causation type  — "The link is causal, not merely correlational"

3. EVERY SUB-CLAIM MUST INTERROGATE THE CORE ASSERTION.
   Each sub-claim must be a statement a reasonable person could DISAGREE WITH
   after seeing evidence. BANNED:
     ✗ definitional restatements  ("Coffee is a beverage", "Cancer is a disease")
     ✗ trivially true framing    ("There is research on X")
     ✗ restating one noun alone  ("Spinach is a vegetable")
   Every sub-claim must directly touch the LINK the original claim is making,
   not a property of one of its nouns in isolation.

4. KEEP EACH SUB-CLAIM ATOMIC.
   One assertion per sub-claim. No "and". No causal chains split across bullets.
   A single causal link stays as one sub-claim — don't split "X causes Y" into
   "X exists" + "Y exists" + "there is a link".

5. SUB-CLAIMS MUST BE DISTINCT.
   Don't paraphrase the same idea three times. If you only have one legitimate
   angle, return one sub-claim — never pad.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EXAMPLE
Input: "Spinach is a top source of iron"
Good output:
{{"sub_claims": [
  "Spinach ranks among the highest plant foods by iron content per serving.",
  "The non-heme iron in spinach is well-absorbed by the human body.",
  "Spinach delivers more dietary iron than comparable leafy greens."
]}}
Bad output (do NOT do this):
{{"sub_claims": [
  "Spinach is a vegetable.",          ← definitional, not interrogative
  "Iron is a mineral.",                ← restates one noun only
  "People eat spinach."                ← trivially true, doesn't test the claim
]}}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Output ONLY valid JSON, no preamble, no markdown:
{{"sub_claims": ["...", "...", "..."]}}

CLAIM: {claim}"""


def decompose(claim: str) -> list[str]:
    log("decompose", f"claim: {claim!r}")
    log("decompose", f"calling {MODEL}")
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": DECOMPOSE_PROMPT.format(claim=claim)}],
        response_format={"type": "json_object"},
    )
    text = (response.choices[0].message.content or "").strip()
    try:
        parsed = json.loads(text)
        result = parsed.get("sub_claims") if isinstance(parsed, dict) else parsed
    except json.JSONDecodeError:
        log("decompose", "JSON parse failed — returning original claim")
        return [claim]
    if isinstance(result, list) and result:
        out = [str(s).strip() for s in result if str(s).strip()]
        log("decompose", f"→ {len(out)} sub-claim(s): {out}")
        return out
    log("decompose", "empty result — returning original claim")
    return [claim]
