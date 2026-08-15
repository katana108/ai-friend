from __future__ import annotations

import json
import time
from typing import Callable, Optional

from ai_friend.config import get_settings, has_api_key
from ai_friend.llm import create_message_stream, response_text
from ai_friend.core.messages import AgentReply, IncomingMessage, ToolTrace
from ai_friend.storage.local_store import LocalStore, now_iso
from ai_friend.tools.local_tools import LocalToolbox

from .context_builder import ContextBuilder


class AgentLoop:
    """Agent runtime: context in, model/tool loop out."""

    max_tool_rounds = 6
    max_tool_calls_total = 20

    def __init__(self, store: LocalStore):
        self.store = store
        self.context_builder = ContextBuilder(store)
        self.toolbox = LocalToolbox(store)

    def handle(
        self,
        incoming: IncomingMessage,
        on_text: Optional[Callable[[str], None]] = None,
    ) -> AgentReply:
        turn_started = time.perf_counter()
        clean = (incoming.text or "").strip()
        if not clean:
            return AgentReply(text="Write a message first.")

        self.store.append_message("user", clean, active_role=incoming.active_role)

        if not has_api_key():
            settings = get_settings()
            response = (
                f"I can open the app, but no API key is configured for `{settings.provider}`. "
                "Add it to `/Users/amikeda/ai-friend/.env`, then restart Streamlit."
            )
            self.store.append_message("assistant", response, active_role=incoming.active_role)
            return AgentReply(text=response)

        settings = get_settings()
        system = self.context_builder.build_system_prompt(active_role=incoming.active_role)
        recent, transcript = self._recent_transcript(settings.recent_context_chars)
        user_content = (
            "Recent conversation:\n"
            f"{transcript}\n\n"
            "Reply to the latest user message naturally. "
            "If a tool would help, call it. "
            "When the user explicitly asks you to remember something, use the memory tool. "
            "When the user explicitly asks you to remember something about them, use the user-memory tool. "
            "Include the active role in memory and proposal tool calls. Mark scope as universal, role, or both; "
            "do not assume an educational observation is a universal personality trait. "
            "When the user says what memory should preserve or prioritize, update memory policy. "
            "When the user asks what you could add to memory about them, what you learned about them, "
            "or what should change about your behavior/persona, create a pending proposal with propose_core_update. "
            "Route facts and durable characteristics about the user to about-you.yaml. "
            "When Sofico is active, route durable evidence about how the user learns, understands, "
            "struggles, or develops to learning/learner-model.yaml. "
            "Route instructions about how you should speak, use emojis, challenge assumptions, or behave globally to soul.yaml. "
            "Route role-specific behavior to roles/<active-role>.yaml and memory-summary rules to memory/policy.yaml. "
            "If behavior should apply in all roles, it belongs in soul.yaml; roles inherit it unless they override it. "
            "If the target is genuinely ambiguous, ask one clarifying question instead of guessing. "
            "When the user asks for a future follow-up, create a reminder in addition to any useful journal note. "
            "Never propose constitution.yaml edits; explain that constitution changes are human-only. "
            "Core file changes must be proposed, not silently applied. "
            "Canonical settings should use a set operation so a newly approved value replaces the old value. "
            "Use append_unique only for genuinely cumulative material such as memory notes. "
            "Pending proposals are reviewed in the Streamlit Memory tab and stored in memory/proposals.yaml; "
            "never invent a pending_proposals folder."
        )
        messages = [{"role": "user", "content": user_content}]
        tool_traces = []
        tool_call_count = 0
        budget_hit = False
        model_durations_ms = []
        tool_duration_ms = 0
        tools = self.toolbox.anthropic_tools()

        try:
            response = ""
            for round_index in range(self.max_tool_rounds + 1):
                model_started = time.perf_counter()
                current = create_message_stream(
                    system=system,
                    messages=messages,
                    max_tokens=900,
                    temperature=0.4,
                    tools=tools,
                    on_text=on_text,
                )
                model_durations_ms.append(round((time.perf_counter() - model_started) * 1000))
                response = response_text(current)
                tool_uses = [
                    block
                    for block in getattr(current, "content", [])
                    if getattr(block, "type", "") == "tool_use"
                ]
                if not tool_uses:
                    break

                messages.append({"role": "assistant", "content": current.content})
                tool_results = []
                for tool_use in tool_uses:
                    if tool_call_count >= self.max_tool_calls_total:
                        budget_hit = True
                        tool_results.append(
                            {
                                "type": "tool_result",
                                "tool_use_id": getattr(tool_use, "id"),
                                "content": (
                                    "Tool budget reached. Stop using tools and give the user "
                                    "a partial answer with what you have, plus what remains."
                                ),
                            }
                        )
                        continue
                    tool_name = str(getattr(tool_use, "name", ""))
                    tool_input = getattr(tool_use, "input", {}) or {}
                    if not isinstance(tool_input, dict):
                        tool_input = {}
                    try:
                        tool_started = time.perf_counter()
                        result = self.toolbox.run(tool_name, tool_input)
                        duration_ms = round((time.perf_counter() - tool_started) * 1000)
                    except Exception as exc:
                        duration_ms = round((time.perf_counter() - tool_started) * 1000)
                        result = self._format_tool_exception(tool_name, exc)
                    tool_duration_ms += duration_ms
                    tool_traces.append(
                        ToolTrace(
                            name=tool_name,
                            input=tool_input,
                            result_preview=result[:500],
                            duration_ms=duration_ms,
                        )
                    )
                    tool_call_count += 1
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": getattr(tool_use, "id"),
                            "content": result,
                        }
                    )
                messages.append({"role": "user", "content": tool_results})
                if budget_hit or round_index >= self.max_tool_rounds:
                    break

            if (not response or budget_hit or tool_call_count > 0) and messages[-1].get("role") == "user":
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Now give the user a real text answer. Do not call more tools. "
                            "If you saved memory, confirm it. If you reached a limit, say what "
                            "you found so far and what remains."
                        ),
                    }
                )
                model_started = time.perf_counter()
                final = create_message_stream(
                    system=system,
                    messages=messages,
                    max_tokens=900,
                    temperature=0.3,
                    on_text=on_text,
                )
                model_durations_ms.append(round((time.perf_counter() - model_started) * 1000))
                response = response_text(final)
        except Exception as exc:
            response = self._format_runtime_exception(exc)

        if not response:
            response = self._fallback_tool_response(tool_traces)
        self.store.append_message("assistant", response, active_role=incoming.active_role)
        total_ms = round((time.perf_counter() - turn_started) * 1000)
        metrics = {
            "created_at": now_iso(),
            "total_ms": total_ms,
            "model_ms": sum(model_durations_ms),
            "model_calls": len(model_durations_ms),
            "model_call_ms": model_durations_ms,
            "tool_ms": tool_duration_ms,
            "tool_calls": tool_call_count,
            "tool_names": [trace.name for trace in tool_traces],
            "recent_message_count": len(recent),
            "recent_context_chars": len(transcript),
            "system_chars": len(system),
            "tool_schema_chars": len(json.dumps(tools)),
        }
        self.store.append_jsonl("runtime/turn_metrics.jsonl", metrics)
        return AgentReply(text=response, tool_traces=tool_traces, metadata={"timings": metrics})

    def reply(self, message: str, active_role: str = "") -> str:
        """Backward-compatible convenience wrapper."""

        return self.handle(
            IncomingMessage(
                user_id=self.store.user_id,
                text=message,
                source="direct",
                active_role=active_role,
            )
        ).text

    def _recent_transcript(self, max_chars: int) -> tuple[list[dict], str]:
        """Select recent messages within a bounded character budget."""

        budget = max(1000, max_chars)
        rows = self.store.conversation_history(limit=30)
        selected = []
        used = 0
        for row in reversed(rows):
            role_context = str(row.get("active_role") or "").strip()
            role_label = f"[role={role_context}] " if role_context else "[role=general] "
            prefix = f"{role_label}{row.get('role')}: "
            content = str(row.get("content") or "")
            line = prefix + content
            remaining = budget - used
            if remaining <= len(prefix):
                break
            if len(line) > remaining:
                line = prefix + content[: max(0, remaining - len(prefix) - 18)] + " [truncated]"
            selected.append({**row, "_transcript_line": line})
            used += len(line) + 1
            if used >= budget:
                break
        selected.reverse()
        transcript = "\n".join(str(row.pop("_transcript_line")) for row in selected)
        return selected, transcript

    def _format_tool_exception(self, tool_name: str, exc: Exception) -> str:
        """Turn tool crashes into model-readable setup/debug messages."""

        message = self._extract_exception_message(exc)
        return (
            f"Tool `{tool_name}` failed before it could return data.\n\n"
            f"Problem: {message}\n\n"
            "Explain this to the user plainly. Do not paste raw tracebacks or huge API URLs."
        )

    def _format_runtime_exception(self, exc: Exception) -> str:
        """Turn runtime/model failures into user-readable messages."""

        message = self._extract_exception_message(exc)
        return (
            "I could not complete that turn.\n\n"
            f"Problem: {message}\n\n"
            "This is an app/runtime problem, not something you said wrong."
        )

    @staticmethod
    def _extract_exception_message(exc: Exception) -> str:
        content = getattr(exc, "content", None)
        if isinstance(content, bytes):
            try:
                parsed = json.loads(content.decode("utf-8", errors="replace"))
                error = parsed.get("error", {}) if isinstance(parsed, dict) else {}
                message = error.get("message")
                if message:
                    return str(message)[:900]
            except Exception:
                pass
        reason = getattr(exc, "reason", "")
        status = getattr(getattr(exc, "resp", None), "status", "")
        raw = str(reason or exc)
        if status:
            raw = f"HTTP {status}: {raw}"
        return raw.replace("\n", " ")[:900]

    @staticmethod
    def _fallback_tool_response(tool_traces: list[ToolTrace]) -> str:
        if not tool_traces:
            return "I could not produce a text reply for that turn."
        names = [trace.name for trace in tool_traces]
        if any(name in {"remember_this", "remember_this_about_user"} for name in names):
            if "remember_this_about_user" in names:
                return "Saved to memory and created a pending profile update for review."
            return "Saved to memory."
        if "create_reminder" in names:
            return "Reminder saved. I will bring it up once on its due day when our conversation starts."
        return (
            "I ran the tool call, but the model did not produce a final text reply. "
            "Please ask again, and I will answer from the tool result."
        )
