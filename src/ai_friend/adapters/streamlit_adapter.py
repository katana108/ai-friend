from __future__ import annotations

from typing import List

import streamlit as st

from ai_friend.core.messages import IncomingMessage
from ai_friend.storage.local_store import LocalStore


class StreamlitAdapter:
    """Thin Streamlit adapter.

    This class owns Streamlit-specific UI mechanics only. It does not decide
    what the friend means, which tools to use, or what should be remembered.
    """

    source = "streamlit"

    def __init__(self, store: LocalStore):
        self.store = store

    def select_active_role(self) -> str:
        roles: List[str] = [""] + self.store.role_names()
        return st.selectbox(
            "Active role",
            options=roles,
            format_func=lambda item: "friend" if item == "" else item,
            key="active-role",
        )

    def render_history(self, limit: int = 30, newest_first: bool = False) -> None:
        rows = self.store.conversation_history(limit=limit)
        if newest_first:
            rows = list(reversed(rows))
        for row in rows:
            role = "assistant" if row.get("role") == "assistant" else "user"
            with st.chat_message(role):
                st.markdown(str(row.get("content") or ""))

    def read_chat_input(self, active_role: str) -> IncomingMessage | None:
        with st.form("conversation-form", clear_on_submit=True):
            text = st.text_area("Message your AI friend", height=90)
            submitted = st.form_submit_button("Send")
        if not submitted or not text.strip():
            return None
        return IncomingMessage(
            user_id=self.store.user_id,
            text=text.strip(),
            source=self.source,
            active_role=active_role,
        )
