"""
The LLM judge — sole decision-maker for verdict + base confidence.

Sees the supportive side and the refutative side as two clearly separated,
labelled sections. Must weigh quality over quantity.
"""
import os
import json
from openai import OpenAI

from app.logging_utils import log

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL = os.getenv("MODEL_NAME", "gpt-4o-mini")

JUDGE_PROMPT = """You are a rigorous fact-checking judge. You will be given a claim and two sets of evidence — one retrieved by a query designed to SUPPORT the claim, one retrieved by a query designed to REFUTE it.

Your job is to weigh the evidence and deliver a verdict. Think carefully before concluding.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CLAIM: {sub_claim}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SIDE A — EVIDENCE SUPPORTING THE CLAIM:
{supporting}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SIDE B — EVIDENCE REFUTING THE CLAIM:
{refuting}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

REASONING RULES — follow these in order:

1. SOURCE HIERARCHY matters more than volume.
   Rank sources as follows (highest to lowest):
     systematic review / meta-analysis
     > major health/science body (WHO, CDC, NIH, IARC, Cochrane, FDA, NHS)
     > peer-reviewed primary paper
     > government document
     > mainstream news outlet
     > blog / social media / unknown
   One systematic review on Side B outweighs ten blog posts on Side A.

2. ASSESS WHAT'S ACTUALLY BEING CLAIMED.
   A source saying "X is possibly associated with Y" does NOT support "X causes Y."
   A source saying "no causal link established" does NOT mean "X and Y are unrelated."
   Read the actual claim being evaluated, not a weakened or strengthened version of it.

3. HANDLE EMPTY OR WEAK SIDES CORRECTLY.
   If Side A is empty or contains only low-authority sources:
     → This weakens the claim but does not automatically prove refutation.
   If Side B is empty or contains only low-authority sources:
     → This strengthens the claim but reduce your confidence — the refutative query may have just failed to find good sources.
   An empty side should lower confidence, not change the verdict direction on its own.

4. DISTINGUISH CAUSATION FROM CORRELATION.
   If the claim uses causal language ("causes", "leads to", "results in") but the evidence
   only shows correlation or association, the claim is REFUTED or UNCERTAIN — not SUPPORTED.

5. WHEN TO USE UNCERTAIN.
   Use UNCERTAIN when:
     - High-quality sources genuinely disagree
     - Evidence is present on both sides from comparable authorities
     - The claim is about an active scientific debate with no consensus
   Do NOT use UNCERTAIN just because you are unsure. If one side clearly has better evidence, use SUPPORTED or REFUTED.

6. CONFIDENCE CALIBRATION.
   0.9–1.0: Overwhelming consensus, no credible dissent (reserved for settled science)
   0.75–0.89: Strong majority of quality evidence on one side
   0.60–0.74: Clear lean with some legitimate counterevidence
   0.50–0.59: Genuine ambiguity — use UNCERTAIN here
   Never output below 0.50.

Respond with ONLY valid JSON — no preamble, no markdown, no explanation outside the JSON:
{{
  "verdict": "SUPPORTED" | "REFUTED" | "UNCERTAIN",
  "confidence": <float 0.50–1.0>,
  "stronger_side": "SUPPORTING" | "REFUTING" | "EQUAL",
  "reasoning": "<two sentences: name the strongest source on the winning side and why it outweighs the strongest source on the losing side>"
}}"""


def _format_side(chunks: list[dict]) -> str:
    if not chunks:
        return "  [No evidence retrieved for this side]"
    lines = []
    for i, c in enumerate(chunks, 1):
        source_type = c.get("source_type", "unknown")
        url = c.get("url", "")
        text = (c.get("chunk_text") or "")[:350]
        lines.append(f"  [{i}] SOURCE TYPE: {source_type}\n      URL: {url}\n      TEXT: {text}")
    return "\n\n".join(lines)


def judge(sub_claim: str, supporting: list[dict], refuting: list[dict]) -> dict:
    """
    Ask the judge LLM to weigh both sides and render a verdict.
    Returns {verdict, confidence, stronger_side, reasoning}.
    """
    log("judge", f"calling {MODEL} with {len(supporting)} sup / {len(refuting)} ref chunks")
    prompt = JUDGE_PROMPT.format(
        sub_claim=sub_claim,
        supporting=_format_side(supporting),
        refuting=_format_side(refuting),
    )
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )

    raw = (response.choices[0].message.content or "").strip()

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        log("judge", "JSON parse failed — defaulting to UNCERTAIN")
        result = {}

    verdict = result.get("verdict", "UNCERTAIN")
    if verdict not in ("SUPPORTED", "REFUTED", "UNCERTAIN"):
        verdict = "UNCERTAIN"

    stronger = result.get("stronger_side", "EQUAL")
    if stronger not in ("SUPPORTING", "REFUTING", "EQUAL"):
        stronger = "EQUAL"

    try:
        confidence = float(result.get("confidence", 0.5))
    except (TypeError, ValueError):
        confidence = 0.5
    confidence = max(0.0, min(1.0, confidence))

    log("judge", f"→ verdict={verdict}  confidence={confidence:.2f}  stronger={stronger}")
    return {
        "verdict": verdict,
        "confidence": confidence,
        "stronger_side": stronger,
        "reasoning": result.get("reasoning", ""),
    }
