from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    project_root: Path
    data_path: Path
    user_id: str
    model: str
    provider: str
    api_key: str
    api_base_url: str
    reasoning_mode: str
    timezone: str
    api_timeout_seconds: float
    recent_context_chars: int
    read_roots: List[Path] = field(default_factory=list)
    todo_path: Optional[Path] = None
    calendar_path: Optional[Path] = None
    google_oauth_client_file: Path = Path("")
    google_token_file: Path = Path("")
    google_scopes: List[str] = field(default_factory=list)


def get_settings() -> Settings:
    """Return settings with safe local defaults."""

    data_path = Path(os.getenv("AI_FRIEND_DATA_PATH", "/Users/amikeda/ai-friend-data"))
    configured_roots = [
        Path(item).expanduser()
        for item in os.getenv(
            "AI_FRIEND_READ_ROOTS",
            "/Users/amikeda/Desktop/Athena:/Users/amikeda/Desktop/Papers",
        ).split(":")
        if item.strip()
    ]
    todo_raw = os.getenv("AI_FRIEND_TODO_PATH", "").strip()
    calendar_raw = os.getenv("AI_FRIEND_CALENDAR_PATH", "").strip()
    user_id = os.getenv("AI_FRIEND_USER_ID", "anna")
    google_oauth_raw = os.getenv("GOOGLE_OAUTH_CLIENT_FILE", "").strip()
    google_token_raw = os.getenv("GOOGLE_TOKEN_FILE", "").strip()
    google_scopes = [
        item.strip()
        for item in os.getenv(
            "GOOGLE_SCOPES",
            "https://www.googleapis.com/auth/calendar.calendarlist.readonly "
            "https://www.googleapis.com/auth/calendar.events.readonly "
            "https://www.googleapis.com/auth/drive.readonly",
        ).split()
        if item.strip()
    ]
    provider = os.getenv("AI_FRIEND_PROVIDER", "anthropic").strip().lower()
    if provider == "fireworks":
        api_key = os.getenv("FIREWORKS_API_KEY", "").strip()
        api_base_url = os.getenv(
            "AI_FRIEND_API_BASE_URL",
            "https://api.fireworks.ai/inference",
        ).strip()
        default_model = "accounts/fireworks/models/kimi-k2p6"
    else:
        api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        api_base_url = os.getenv("AI_FRIEND_API_BASE_URL", "").strip()
        default_model = "claude-sonnet-4-5"
    return Settings(
        project_root=PROJECT_ROOT,
        data_path=data_path,
        user_id=user_id,
        model=os.getenv("AI_FRIEND_MODEL", default_model),
        provider=provider,
        api_key=api_key,
        api_base_url=api_base_url,
        reasoning_mode=os.getenv("AI_FRIEND_REASONING_MODE", "disabled").strip().lower(),
        timezone=os.getenv("AI_FRIEND_TIMEZONE", "Europe/Lisbon"),
        api_timeout_seconds=float(os.getenv("AI_FRIEND_API_TIMEOUT_SECONDS", "45")),
        recent_context_chars=int(os.getenv("AI_FRIEND_RECENT_CONTEXT_CHARS", "6000")),
        read_roots=configured_roots,
        todo_path=Path(todo_raw).expanduser() if todo_raw else None,
        calendar_path=Path(calendar_raw).expanduser() if calendar_raw else None,
        google_oauth_client_file=(
            Path(google_oauth_raw).expanduser()
            if google_oauth_raw
            else data_path / user_id / "google" / "oauth_client.json"
        ),
        google_token_file=(
            Path(google_token_raw).expanduser()
            if google_token_raw
            else data_path / user_id / "google" / "token.json"
        ),
        google_scopes=google_scopes,
    )


def has_api_key() -> bool:
    """Return whether a real API key is available without exposing it."""

    return bool(get_settings().api_key)
