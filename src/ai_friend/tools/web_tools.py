from __future__ import annotations

import re
import urllib.request
from html import unescape
from urllib.parse import urlparse


def fetch_url(url: str, max_chars: int = 12000) -> str:
    """Fetch and lightly clean a public HTTP(S) URL."""

    clean_url = str(url or "").strip()
    parsed = urlparse(clean_url)
    if parsed.scheme not in {"http", "https"}:
        return "Refused: only http and https URLs are supported."
    max_chars = max(1000, min(int(max_chars or 12000), 50000))
    request = urllib.request.Request(
        clean_url,
        headers={
            "User-Agent": "ai-friend-local-research/0.1",
            "Accept": "text/html,text/plain,application/json,*/*",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            content_type = response.headers.get("content-type", "")
            raw = response.read(max_chars * 4)
    except Exception as exc:
        return f"Could not fetch URL: {exc}"

    text = raw.decode("utf-8", errors="replace")
    if "html" in content_type.lower() or "<html" in text[:500].lower():
        text = _html_to_text(text)
    return text[:max_chars]


def _html_to_text(html: str) -> str:
    html = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)
    html = re.sub(r"(?is)<br\s*/?>", "\n", html)
    html = re.sub(r"(?is)</p>", "\n", html)
    html = re.sub(r"(?is)<.*?>", " ", html)
    html = unescape(html)
    html = re.sub(r"[ \t]+", " ", html)
    html = re.sub(r"\n\s*\n\s*", "\n\n", html)
    return html.strip()
