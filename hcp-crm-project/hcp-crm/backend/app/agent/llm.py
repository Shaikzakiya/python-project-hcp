"""
Thin wrapper around Groq's chat completion API.

Primary model: gemma2-9b-it (fast, low-cost — used for the bulk of
interaction parsing / summarization / entity extraction).

Fallback model: llama-3.3-70b-versatile — used when a task needs
stronger reasoning (e.g. disambiguating a vague chat message, or when
the primary model's JSON output fails to parse).
"""
import json
from groq import Groq
from app.config import settings

_client = Groq(api_key=settings.groq_api_key) if settings.groq_api_key else None


def _get_client():
    global _client
    if _client is None:
        _client = Groq(api_key=settings.groq_api_key)
    return _client


def chat_completion(messages, model: str = None, json_mode: bool = False, temperature: float = 0.2):
    """Call Groq chat completion. Falls back to the larger model on failure."""
    client = _get_client()
    model = model or settings.groq_model
    kwargs = {}
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            **kwargs,
        )
        return resp.choices[0].message.content
    except Exception:
        # Retry once with the larger fallback model
        resp = client.chat.completions.create(
            model=settings.groq_fallback_model,
            messages=messages,
            temperature=temperature,
            **kwargs,
        )
        return resp.choices[0].message.content


def extract_json(text: str) -> dict:
    """Best-effort JSON extraction from an LLM response."""
    try:
        return json.loads(text)
    except Exception:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end != -1:
            try:
                return json.loads(text[start:end + 1])
            except Exception:
                pass
        return {}
