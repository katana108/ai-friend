from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import yaml

from ai_friend.config import get_settings
from ai_friend.storage.local_store import LocalStore


class ContextBuilder:
    """Build the small runtime context read on each turn."""

    def __init__(self, store: LocalStore):
        self.store = store

    def build_system_prompt(self, active_role: str = "") -> str:
        settings = get_settings()
        try:
            local_now = datetime.now(ZoneInfo(settings.timezone))
        except Exception:
            local_now = datetime.now().astimezone()
        soul = self.store.read_yaml("soul.yaml")
        constitution = self.store.read_yaml("constitution.yaml")
        about_you = self.store.read_yaml("about-you.yaml")
        role_data = self.store.read_yaml(f"roles/{active_role}.yaml") if active_role else {}
        memory_policy = self.store.read_yaml("memory/policy.yaml")
        learner_model = (
            self.store.read_yaml("learning/learner-model.yaml")
            if active_role == "sofico"
            else {}
        )
        recent_memory = {
            "latest_daily_summary": self._latest_summary("daily", max_chars=4000),
            "latest_weekly_summary": self._latest_summary("weekly", max_chars=4000),
        }

        name = soul.get("name") or "AI Friend"
        context = {
            "runtime_clock": {
                "local_datetime": local_now.isoformat(timespec="seconds"),
                "local_date": local_now.date().isoformat(),
                "timezone": settings.timezone,
            },
            "soul": soul,
            "constitution": constitution,
            "about_you": about_you,
            "active_role": active_role or None,
            "role": role_data,
            "role_learner_model": learner_model,
            "memory_policy": memory_policy,
            "recent_memory": recent_memory,
        }

        return (
            f"You are {name}, one AI friend with optional roles.\n"
            "This is the clean ai-friend framework. Do not assume Slack, old tutor routing, or legacy onboarding.\n"
            "Be conversation-first. Use the loaded files as current context, not as prison bars.\n"
            "If information is missing, ask a natural clarifying question.\n"
            "Do not claim tool access that is not connected yet.\n"
            "The runtime clock below is authoritative for the current local date and time.\n"
            "Respect constitution boundaries. Ask before irreversible or external actions.\n\n"
            "Constitution is human-only: do not propose or apply constitution edits.\n"
            "Soul provides global defaults. An active role inherits soul and overrides only fields it explicitly defines.\n"
            "About-you describes the user; it is not a place for instructions about Sofi's voice or behavior.\n"
            "Memory is shared across roles. Use shared memory and the active role's entries; treat another role's "
            "private details as background evidence only when genuinely relevant.\n"
            "When Sofico is active, the learner model describes evolving educational evidence about the user. "
            "It does not replace the universal about-you profile.\n"
            "If the user asks what should be remembered, learned, added about them, "
            "or changed about you, create a pending proposal instead of only discussing it.\n\n"
            "Loaded context:\n"
            f"{yaml.safe_dump(context, sort_keys=False, allow_unicode=False)}"
        )

    def _latest_summary(self, summary_type: str, *, max_chars: int) -> str:
        directory = self.store.path(f"memory/summaries/{summary_type}")
        paths = sorted(directory.glob("*.md")) if directory.exists() else []
        if not paths:
            return ""
        text = paths[-1].read_text(encoding="utf-8", errors="replace")
        return text[-max_chars:]
