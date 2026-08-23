"""
Thin wrapper around the OpenAI Chat Completions API. Every call site should check
`is_available()` first and be prepared to use the template fallback in
question_generator.py -- the system must run end-to-end with zero API keys.
"""
import json
from typing import Optional

from app.config import settings

_client = None


def is_available() -> bool:
    return bool(settings.openai_api_key)


def _get_client():
    global _client
    if _client is None:
        import openai

        _client = openai.OpenAI(api_key=settings.openai_api_key)
    return _client


def complete_json(system_prompt: str, user_prompt: str) -> Optional[dict]:
    """
    Call OpenAI and parse a strict-JSON response. Returns None (never raises) if
    the API key isn't configured, the call fails, or the response isn't valid JSON,
    so callers can transparently fall back to the template generator.
    """
    if not is_available():
        return None
    try:
        client = _get_client()
        model_name = getattr(settings, "openai_model", "gpt-4o-mini")
        
        response = client.chat.completions.create(
            model=model_name,
            max_tokens=1500,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        text = response.choices[0].message.content or ""
        text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        return json.loads(text)
    except Exception:
        return None