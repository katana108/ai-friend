from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional

from .config import get_settings, has_api_key


def _anthropic_client(settings: Any) -> Any:
    """Create a client for Anthropic or an Anthropic-compatible provider."""

    from anthropic import Anthropic

    kwargs: Dict[str, Any] = {
        "api_key": settings.api_key,
        "timeout": settings.api_timeout_seconds,
        "max_retries": 0,
    }
    if settings.api_base_url:
        kwargs["base_url"] = settings.api_base_url
    return Anthropic(**kwargs)


def _provider_request_options(settings: Any) -> Dict[str, Any]:
    if settings.provider == "fireworks" and settings.reasoning_mode == "disabled":
        return {"thinking": {"type": "disabled"}}
    return {}


def complete_text(
    *,
    system: str,
    user: str,
    max_tokens: int = 900,
    temperature: float = 0.2,
    model: Optional[str] = None,
) -> str:
    """Call Anthropic and return text.

    The import is inside the function so the app can still open without
    Anthropic installed or configured.
    """

    if not has_api_key():
        raise RuntimeError("ANTHROPIC_API_KEY is not configured.")

    settings = get_settings()
    client = _anthropic_client(settings)
    response = client.messages.create(
        model=model or settings.model,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system,
        messages=[{"role": "user", "content": user}],
        **_provider_request_options(settings),
    )
    for block in response.content:
        text = getattr(block, "text", "")
        if text:
            return text.strip()
    return ""


def create_message(
    *,
    system: str,
    messages: List[Dict[str, Any]],
    max_tokens: int = 900,
    temperature: float = 0.2,
    model: Optional[str] = None,
    tools: Optional[List[Dict[str, Any]]] = None,
) -> Any:
    """Create an Anthropic message and return the native response object."""

    if not has_api_key():
        raise RuntimeError("ANTHROPIC_API_KEY is not configured.")

    settings = get_settings()
    client = _anthropic_client(settings)
    kwargs: Dict[str, Any] = {
        "model": model or settings.model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system,
        "messages": messages,
        **_provider_request_options(settings),
    }
    if tools:
        kwargs["tools"] = tools
    return client.messages.create(**kwargs)


def create_message_stream(
    *,
    system: str,
    messages: List[Dict[str, Any]],
    on_text: Optional[Callable[[str], None]] = None,
    max_tokens: int = 900,
    temperature: float = 0.2,
    model: Optional[str] = None,
    tools: Optional[List[Dict[str, Any]]] = None,
) -> Any:
    """Create an Anthropic message while forwarding text deltas to the UI."""

    if not has_api_key():
        raise RuntimeError("ANTHROPIC_API_KEY is not configured.")

    settings = get_settings()
    client = _anthropic_client(settings)
    kwargs: Dict[str, Any] = {
        "model": model or settings.model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system,
        "messages": messages,
        **_provider_request_options(settings),
    }
    if tools:
        kwargs["tools"] = tools
    with client.messages.stream(**kwargs) as stream:
        for delta in stream.text_stream:
            if on_text:
                on_text(delta)
        return stream.get_final_message()


def response_text(response: Any) -> str:
    """Extract all text blocks from an Anthropic response."""

    parts: List[str] = []
    for block in getattr(response, "content", []):
        text = getattr(block, "text", "")
        if text:
            parts.append(text.strip())
    return "\n\n".join(parts).strip()


def parse_json_object(text: str) -> Dict[str, Any]:
    """Parse a JSON object from model text."""

    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end < start:
        return {}
    try:
        parsed = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}
