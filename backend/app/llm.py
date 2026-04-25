"""Shared OpenAI client + JSON-mode chat helper for the planning pipeline."""
import os
import json
from openai import OpenAI

from app.logging_utils import log

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL = os.getenv("MODEL_NAME", "gpt-4o-mini")


def chat_json(prompt: str, *, stage: str, model: str | None = None) -> dict:
    """Run a single-turn JSON-mode chat completion. Returns {} on parse failure."""
    use_model = model or MODEL
    log(stage, f"calling {use_model}")
    response = client.chat.completions.create(
        model=use_model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )
    raw = (response.choices[0].message.content or "").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        log(stage, "JSON parse failed — returning empty dict")
        return {}
