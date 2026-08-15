from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass(frozen=True)
class IncomingMessage:
    """Normalized message from any platform adapter.

    Streamlit, Telegram, Slack, Discord, and future interfaces should all
    convert their platform-specific event shape into this small object.
    """

    user_id: str
    text: str
    source: str
    active_role: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ToolTrace:
    """One tool call observed during a model turn."""

    name: str
    input: Dict[str, Any]
    result_preview: str
    duration_ms: int = 0


@dataclass(frozen=True)
class AgentReply:
    """Normalized reply returned by the runtime to an adapter."""

    text: str
    tool_traces: List[ToolTrace] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
