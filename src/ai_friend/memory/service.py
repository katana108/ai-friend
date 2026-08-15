from __future__ import annotations

import json
import re
from copy import deepcopy
from datetime import date, datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4
from zoneinfo import ZoneInfo

import yaml

from ai_friend.config import get_settings, has_api_key
from ai_friend.genesis.session import deep_merge
from ai_friend.llm import complete_text
from ai_friend.memory.reminders import ReminderService
from ai_friend.storage.local_store import LocalStore, now_iso


def _local_timezone() -> ZoneInfo:
    try:
        return ZoneInfo(get_settings().timezone)
    except Exception:
        return ZoneInfo("UTC")


def _local_now() -> datetime:
    return datetime.now(_local_timezone())


def _today() -> str:
    return _local_now().date().isoformat()


def _timestamp_local_date(value: str) -> Optional[date]:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=_local_timezone())
    return parsed.astimezone(_local_timezone()).date()


def _week_key(day: Optional[datetime] = None) -> str:
    current = day or _local_now()
    iso = current.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def _month_key(day: Optional[datetime] = None) -> str:
    current = day or _local_now()
    return f"{current.year}-{current.month:02d}"


def render_markdown(title: str, data: Dict[str, Any]) -> str:
    body = yaml.safe_dump(data, sort_keys=False, allow_unicode=False).strip()
    return f"# {title}\n\n```yaml\n{body}\n```\n"


def apply_operations(base: Dict[str, Any], operations: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Apply explicit path operations to canonical state."""

    for operation in operations:
        op = str(operation.get("op") or "").strip()
        path = str(operation.get("path") or "").strip()
        parts = path.split(".") if path else []
        if op not in {"set", "append_unique"} or not parts:
            raise ValueError(f"Unsupported proposal operation: {operation}")
        if "/" in path or any(not part or part.startswith("_") for part in parts):
            raise ValueError(f"Unsafe proposal path: {path}")

        parent = base
        for part in parts[:-1]:
            existing = parent.get(part)
            if existing is None:
                parent[part] = {}
            elif not isinstance(existing, dict):
                raise ValueError(f"Cannot descend into non-object path: {path}")
            parent = parent[part]

        key = parts[-1]
        value = deepcopy(operation.get("value"))
        if op == "set":
            parent[key] = value
            continue

        current = parent.setdefault(key, [])
        if not isinstance(current, list):
            raise ValueError(f"append_unique requires a list at: {path}")
        additions = value if isinstance(value, list) else [value]
        for item in additions:
            if item not in current:
                current.append(item)
    return base


HUMAN_ONLY_TARGETS = {"constitution.yaml"}
APPROVED_PROPOSAL_TARGETS = {
    "soul.yaml",
    "about-you.yaml",
    "learning/learner-model.yaml",
    "memory/policy.yaml",
}
PROPOSAL_CHANGE_TYPES = {
    "user_model_update",
    "learner_model_update",
    "soul_update",
    "role_update",
    "memory_policy_update",
}


class MemoryService:
    """File-first memory service.

    The journal is append-only. Core profile/persona files change only through
    approved proposals.
    """

    state_file = "memory/state.yaml"
    proposals_yaml = "memory/proposals.yaml"
    proposals_md = "memory/proposals.md"
    open_questions = "memory/open-questions.md"
    policy_file = "memory/policy.yaml"

    def __init__(self, store: LocalStore):
        self.store = store
        self._ensure_memory_dirs()

    def _ensure_memory_dirs(self) -> None:
        for relative in [
            "memory/journal",
            "memory/summaries/daily",
            "memory/summaries/weekly",
            "memory/summaries/monthly",
        ]:
            self.store.path(relative).mkdir(parents=True, exist_ok=True)

    def state(self) -> Dict[str, Any]:
        state = self.store.read_yaml(self.state_file)
        if state:
            return state
        return {
            "schema_version": 1,
            "created_at": now_iso(),
            "last_daily_summary_date": "",
            "last_weekly_summary_key": "",
            "last_monthly_summary_key": "",
        }

    def policy(self) -> Dict[str, Any]:
        policy = self.store.read_yaml(self.policy_file)
        if policy:
            return policy
        return {
            "schema_version": 1,
            "summary_priorities": [
                "factual decisions",
                "explicit things the user asked Sofi to remember",
                "user preferences",
                "emotional tone",
                "frustration or confusion",
                "failed interactions and tool/path problems",
                "open loops",
            ],
            "subjective_observation_rules": [
                "mark observations as interpretation, not fact",
                "include evidence",
                "include confidence",
                "do not turn one intense moment into a fixed trait",
            ],
        }

    def save_policy(self, policy: Dict[str, Any]) -> None:
        self.store.write_yaml(self.policy_file, policy)

    def update_memory_policy(
        self,
        *,
        summary_priority: str = "",
        note: str = "",
        source: str = "manual",
    ) -> Dict[str, Any]:
        policy = self.policy()
        if summary_priority.strip():
            priorities = policy.setdefault("summary_priorities", [])
            if summary_priority.strip() not in priorities:
                priorities.append(summary_priority.strip())
        if note.strip():
            notes = policy.setdefault("notes", [])
            notes.append({"created_at": now_iso(), "source": source, "text": note.strip()})
        policy["updated_at"] = now_iso()
        self.save_policy(policy)
        return policy

    def save_state(self, state: Dict[str, Any]) -> None:
        self.store.write_yaml(self.state_file, state)

    def journal_path_for_date(self, date_text: Optional[str] = None) -> str:
        return f"memory/journal/{date_text or _today()}.md"

    def append_journal_entry(
        self,
        *,
        topic: str,
        what_happened: str,
        learned_about_user: str = "",
        emotional_tone: str = "",
        emotion_evidence: str = "",
        subjective_observation: str = "",
        evidence: Optional[List[str]] = None,
        confidence: str = "",
        open_thread: str = "",
        role: str = "",
        scope: str = "universal",
        source: str = "manual",
        date_text: Optional[str] = None,
    ) -> str:
        path_name = self.journal_path_for_date(date_text)
        path = self.store.path(path_name)
        timestamp = _local_now().strftime("%H:%M")
        if not path.exists():
            path.write_text(f"# Memory Journal - {date_text or _today()}\n\n", encoding="utf-8")

        safe_topic = topic.strip() or "Memory note"
        evidence = evidence or []
        normalized_scope = scope if scope in {"universal", "role", "both"} else "universal"
        if normalized_scope == "role" and not role.strip():
            normalized_scope = "universal"
        block = [
            f"## {timestamp} - {safe_topic}",
            "",
            f"- source: {source}",
            f"- role: {role or 'general'}",
            f"- scope: {normalized_scope}",
            f"- what happened: {what_happened.strip() or 'Not specified.'}",
        ]
        if learned_about_user.strip():
            block.append(f"- what I learned about the user: {learned_about_user.strip()}")
        if emotional_tone.strip():
            block.extend(
                [
                    f"- emotional tone: {emotional_tone.strip()}",
                    f"- emotional tone evidence: {emotion_evidence.strip() or 'not specified'}",
                    f"- emotional tone confidence: {confidence or 'unspecified'}",
                ]
            )
        if subjective_observation.strip():
            block.extend(
                [
                    f"- subjective observation: {subjective_observation.strip()}",
                    f"- observation confidence: {confidence or 'unspecified'}",
                    "- observation rule: interpretation, not fact",
                ]
            )
        for item in evidence:
            if str(item).strip():
                block.append(f"- evidence: {str(item).strip()}")
        if open_thread.strip():
            block.append(f"- open thread: {open_thread.strip()}")
        block.append("")
        with path.open("a", encoding="utf-8") as handle:
            handle.write("\n".join(block) + "\n")
        return str(path)

    def remember_this(
        self,
        text: str,
        *,
        role: str = "",
        scope: str = "universal",
        source: str = "tool",
        learned_about_user: str = "",
        emotional_tone: str = "",
        emotion_evidence: str = "",
        confidence: str = "",
    ) -> str:
        self._maybe_update_policy_from_memory_text(text, source=source)
        return self.append_journal_entry(
            topic="User asked Sofi to remember",
            what_happened=text,
            learned_about_user=learned_about_user,
            emotional_tone=emotional_tone,
            emotion_evidence=emotion_evidence,
            confidence=confidence,
            role=role,
            scope=scope,
            source=source,
        )

    def remember_this_about_user(self, text: str, *, role: str = "", source: str = "tool") -> str:
        journal_path = self.remember_this(
            text,
            role=role,
            scope="universal",
            source=source,
            learned_about_user=text,
        )
        created_at = now_iso()
        memory_note = {
            "created_at": created_at,
            "source": "explicit_user_memory_request",
            "text": text,
        }
        proposal = self.create_proposal(
            target_file="about-you.yaml",
            target_section="memory_notes",
            change_type="user_model_update",
            proposal=text,
            rationale="The user explicitly asked Sofi to remember this about them.",
            evidence=[text],
            confidence="high",
            source=source,
            patch={"memory_notes": [memory_note]},
            operations=[
                {
                    "op": "append_unique",
                    "path": "memory_notes",
                    "value": memory_note,
                }
            ],
            role_context=role,
            memory_scope="universal",
        )
        return json.dumps({"journal_path": journal_path, "proposal": proposal}, indent=2)

    def read_recent_memory(
        self,
        days: int = 7,
        max_chars: int = 20000,
        role: str = "",
    ) -> str:
        files = sorted(self.store.path("memory/journal").glob("*.md"))[-max(1, days) :]
        parts: List[str] = []
        for path in files:
            text = path.read_text(encoding="utf-8", errors="replace")
            parts.append(self._filter_journal_for_role(text, role))
        return "\n\n".join(parts)[-max_chars:] if parts else "No memory journal entries yet."

    def summary_archive(self, summary_type: str = "daily", limit: int = 20) -> List[Dict[str, str]]:
        safe_type = summary_type if summary_type in {"daily", "weekly", "monthly"} else "daily"
        directory = self.store.path(f"memory/summaries/{safe_type}")
        rows = []
        for path in sorted(directory.glob("*.md"), reverse=True)[: max(1, min(limit, 100))]:
            rows.append(
                {
                    "name": path.name,
                    "relative_path": str(path.relative_to(self.store.user_dir)),
                    "updated_at": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
                }
            )
        return rows

    def search_memory(self, query: str, max_results: int = 20) -> str:
        clean = query.strip().lower()
        if not clean:
            return "Missing required query."
        results: List[str] = []
        for path in sorted(self.store.path("memory").rglob("*.md")):
            if len(results) >= max_results:
                break
            text = path.read_text(encoding="utf-8", errors="replace")
            idx = text.lower().find(clean)
            if idx < 0:
                continue
            start = max(0, idx - 220)
            end = min(len(text), idx + 520)
            relative = path.relative_to(self.store.user_dir)
            snippet = re.sub(r"\s+", " ", text[start:end]).strip()
            results.append(f"{relative}: {snippet}")
        return "No memory matches found." if not results else "\n".join(results)

    def add_open_question(
        self,
        question: str,
        *,
        context: str = "",
        role: str = "",
        scope: str = "universal",
        source: str = "manual",
    ) -> str:
        path = self.store.path(self.open_questions)
        if not path.exists():
            path.write_text("# Open Memory Questions\n\n", encoding="utf-8")
        block = [
            f"- created_at: {now_iso()}",
            f"  source: {source}",
            f"  role: {role or 'general'}",
            f"  scope: {scope if scope in {'universal', 'role', 'both'} else 'universal'}",
            f"  question: {question.strip()}",
        ]
        if context.strip():
            block.append(f"  context: {context.strip()}")
        with path.open("a", encoding="utf-8") as handle:
            handle.write("\n".join(block) + "\n")
        return str(path)

    def proposals(self) -> List[Dict[str, Any]]:
        data = self.store.read_yaml(self.proposals_yaml)
        items = data.get("proposals", []) if isinstance(data, dict) else []
        return items if isinstance(items, list) else []

    def save_proposals(self, proposals: List[Dict[str, Any]]) -> None:
        data = {"schema_version": 1, "updated_at": now_iso(), "proposals": proposals}
        self.store.write_yaml(self.proposals_yaml, data)
        self.store.write_text(self.proposals_md, self._render_proposals_markdown(proposals))

    def create_proposal(
        self,
        *,
        target_file: str,
        target_section: str,
        change_type: str,
        proposal: str,
        rationale: str,
        evidence: Optional[List[str]] = None,
        confidence: str = "medium",
        source: str = "manual",
        patch: Optional[Dict[str, Any]] = None,
        operations: Optional[List[Dict[str, Any]]] = None,
        role_context: str = "",
        memory_scope: str = "universal",
    ) -> Dict[str, Any]:
        target_file = target_file.strip()
        if target_file in HUMAN_ONLY_TARGETS:
            return {
                "id": "",
                "created_at": now_iso(),
                "target_file": target_file,
                "target_section": target_section,
                "change_type": "human_only_constitution_change",
                "proposal": proposal,
                "rationale": (
                    "Refused: constitution.yaml is human-only. Sofi may summarize "
                    "the issue, but cannot create or apply constitution proposals."
                ),
                "evidence": evidence or [],
                "confidence": confidence,
                "source": source,
                "patch": patch or {},
                "operations": operations or [],
                "status": "refused",
                "reviewed_at": now_iso(),
                "applied_at": "",
                "applied_by": "",
            }
        if not self._is_approved_core_target(target_file):
            return {
                "id": "",
                "created_at": now_iso(),
                "target_file": target_file,
                "target_section": target_section,
                "change_type": "invalid_target",
                "proposal": proposal,
                "rationale": (
                    "Refused: proposals may target only soul.yaml, about-you.yaml, "
                    "roles/*.yaml, learning/learner-model.yaml, or memory/policy.yaml. "
                    "Journal entries are direct "
                    "memory records, not proposals."
                ),
                "evidence": evidence or [],
                "confidence": confidence,
                "source": source,
                "patch": patch or {},
                "operations": operations or [],
                "status": "refused",
                "reviewed_at": now_iso(),
                "applied_at": "",
                "applied_by": "",
            }
        try:
            for operation in operations or []:
                apply_operations({}, [operation])
        except ValueError as exc:
            return {
                "id": "",
                "created_at": now_iso(),
                "target_file": target_file,
                "target_section": target_section,
                "change_type": "invalid_operation",
                "proposal": proposal,
                "rationale": f"Refused: {exc}",
                "evidence": evidence or [],
                "confidence": confidence,
                "source": source,
                "patch": patch or {},
                "operations": operations or [],
                "status": "refused",
                "reviewed_at": now_iso(),
                "applied_at": "",
                "applied_by": "",
            }
        change_type = self._normalize_change_type(target_file, change_type)
        item = {
            "id": f"mem-{uuid4().hex[:10]}",
            "created_at": now_iso(),
            "target_file": target_file,
            "target_section": target_section,
            "change_type": change_type,
            "proposal": proposal,
            "rationale": rationale,
            "evidence": evidence or [],
            "confidence": confidence,
            "source": source,
            "role_context": role_context,
            "memory_scope": (
                memory_scope if memory_scope in {"universal", "role", "both"} else "universal"
            ),
            "patch": patch or {},
            "operations": operations or [],
            "review_location": "Streamlit Memory tab; backing file: memory/proposals.yaml",
            "status": "pending",
            "reviewed_at": "",
            "applied_at": "",
            "applied_by": "",
        }
        proposals = self.proposals()
        proposals.append(item)
        self.save_proposals(proposals)
        return item

    def approve_proposal(self, proposal_id: str) -> Dict[str, Any]:
        proposals = self.proposals()
        selected = None
        for item in proposals:
            if item.get("id") == proposal_id:
                selected = item
                break
        if not selected:
            return {"ok": False, "message": f"Proposal not found: {proposal_id}"}
        if selected.get("status") != "pending":
            return {"ok": False, "message": "Only pending proposals can be approved."}

        target_file = str(selected.get("target_file") or "").strip()
        patch = selected.get("patch") or {}
        operations = selected.get("operations") or []
        if not self._is_approved_core_target(target_file):
            return {
                "ok": False,
                "message": (
                    "Proposal target is not an approved core file. "
                    "Allowed: soul.yaml, about-you.yaml, learning/learner-model.yaml, "
                    "roles/*.yaml, memory/policy.yaml. "
                    "constitution.yaml is human-only."
                ),
            }
        if not target_file.endswith(".yaml"):
            return {"ok": False, "message": "Only YAML target files are supported for approval."}
        if not isinstance(patch, dict):
            return {"ok": False, "message": "Proposal patch must be an object."}
        if not isinstance(operations, list):
            return {"ok": False, "message": "Proposal operations must be a list."}
        if not patch and not operations:
            return {"ok": False, "message": "Proposal has no structured change to apply."}

        current = self.store.read_yaml(target_file)
        try:
            if operations:
                apply_operations(current, operations)
            elif selected.get("target_section") == "memory_notes":
                apply_operations(
                    current,
                    [{"op": "append_unique", "path": "memory_notes", "value": patch.get("memory_notes", [])}],
                )
            else:
                # Legacy proposals treat their patch as desired canonical state.
                # Nested dictionaries merge, while lists and scalar values replace.
                deep_merge(current, patch)
        except ValueError as exc:
            return {"ok": False, "message": f"Proposal could not be applied safely: {exc}"}
        self.store.write_yaml(target_file, current)
        md_name = target_file.replace(".yaml", ".md")
        title = target_file.rsplit("/", 1)[-1].replace(".yaml", "").replace("-", " ").title()
        if self.store.path(md_name).exists() or target_file != self.policy_file:
            self.store.write_text(md_name, render_markdown(title, current))

        selected["status"] = "approved"
        selected["reviewed_at"] = now_iso()
        selected["applied_at"] = selected["reviewed_at"]
        selected["applied_by"] = "human_click"
        self.save_proposals(proposals)
        return {"ok": True, "message": f"Approved and applied to {target_file}.", "proposal": selected}

    def _is_approved_core_target(self, target_file: str) -> bool:
        if target_file in APPROVED_PROPOSAL_TARGETS:
            return True
        return target_file.startswith("roles/") and target_file.endswith(".yaml") and ".." not in target_file

    def _normalize_change_type(self, target_file: str, change_type: str) -> str:
        if change_type in PROPOSAL_CHANGE_TYPES:
            return change_type
        if target_file == "about-you.yaml":
            return "user_model_update"
        if target_file == "learning/learner-model.yaml":
            return "learner_model_update"
        if target_file == "soul.yaml":
            return "soul_update"
        if target_file == self.policy_file:
            return "memory_policy_update"
        if target_file.startswith("roles/"):
            return "role_update"
        return change_type or "memory_proposal"

    def reject_proposal(self, proposal_id: str, reason: str = "") -> Dict[str, Any]:
        proposals = self.proposals()
        for item in proposals:
            if item.get("id") == proposal_id:
                if item.get("status") != "pending":
                    return {"ok": False, "message": "Only pending proposals can be rejected."}
                item["status"] = "rejected"
                item["reviewed_at"] = now_iso()
                item["review_reason"] = reason
                self.save_proposals(proposals)
                return {"ok": True, "message": f"Rejected {proposal_id}.", "proposal": item}
        return {"ok": False, "message": f"Proposal not found: {proposal_id}"}

    def run_daily_summary(self, date_text: Optional[str] = None) -> Dict[str, Any]:
        day = date_text or _today()
        source_path = self.store.path(self.journal_path_for_date(day))
        source_parts = []
        if source_path.exists():
            source_parts.append(source_path.read_text(encoding="utf-8", errors="replace"))
        conversation = self._conversation_for_day(day)
        if conversation:
            source_parts.append("## Conversation log\n\n" + conversation)
        if not source_parts:
            return {"ok": False, "message": f"No journal or conversation exists for {day}."}
        source_text = "\n\n".join(source_parts)
        try:
            summary = self._summarize_journal(source_text, period="daily", period_key=day)
        except RuntimeError as exc:
            return {
                "ok": False,
                "message": f"Daily summary for {day} was not written.",
                "error": str(exc),
                "source_preserved": True,
            }
        out_name = f"memory/summaries/daily/{day}.md"
        self.store.write_text(out_name, summary)
        state = self.state()
        previous = str(state.get("last_daily_summary_date") or "")
        state["last_daily_summary_date"] = max(previous, day)
        state["last_daily_summary_at"] = now_iso()
        self.save_state(state)
        return {"ok": True, "message": f"Daily summary written for {day}.", "path": str(self.store.path(out_name))}

    def run_weekly_summary(self, week_key: Optional[str] = None) -> Dict[str, Any]:
        key = week_key or _week_key()
        daily_dir = self.store.path("memory/summaries/daily")
        parts = []
        for path in sorted(daily_dir.glob("*.md")):
            if self._date_to_week_key(path.stem) == key:
                parts.append(path.read_text(encoding="utf-8", errors="replace"))
        if not parts:
            return {"ok": False, "message": f"No daily summaries found for {key}."}
        try:
            summary = self._summarize_journal("\n\n".join(parts), period="weekly", period_key=key)
        except RuntimeError as exc:
            return {
                "ok": False,
                "message": f"Weekly summary for {key} was not written.",
                "error": str(exc),
                "source_preserved": True,
            }
        out_name = f"memory/summaries/weekly/{key}.md"
        self.store.write_text(out_name, summary)
        state = self.state()
        state["last_weekly_summary_key"] = key
        state["last_weekly_summary_at"] = now_iso()
        self.save_state(state)
        return {"ok": True, "message": f"Weekly summary written for {key}.", "path": str(self.store.path(out_name))}

    def startup_catchup(self) -> Dict[str, Any]:
        """Summarize missed completed activity days and report a conversation gap."""

        today = _local_now().date()
        activity_dates = set()
        for path in self.store.path("memory/journal").glob("*.md"):
            try:
                activity_dates.add(date.fromisoformat(path.stem))
            except ValueError:
                continue
        for row in self.store.conversation_history(limit=None):
            local_day = _timestamp_local_date(str(row.get("created_at") or ""))
            if local_day:
                activity_dates.add(local_day)

        completed = sorted(day for day in activity_dates if day < today)
        summarized = {path.stem for path in self.store.path("memory/summaries/daily").glob("*.md")}
        due = [day for day in completed if day.isoformat() not in summarized]
        results = [self.run_daily_summary(day.isoformat()) for day in due]
        failures = [item for item in results if not item.get("ok")]

        gap_days = (today - completed[-1]).days if completed else 0
        absence_prompt = ""
        if gap_days >= 2:
            absence_prompt = (
                f"It has been {gap_days} days since our last recorded conversation day. "
                "What have you been up to?"
            )
        return {
            "ok": not failures,
            "ran": bool(results),
            "summaries_written": [item.get("path") for item in results if item.get("ok")],
            "failures": failures,
            "gap_days": gap_days,
            "absence_prompt": absence_prompt,
            "message": (
                f"Startup memory catch-up wrote {len(results) - len(failures)} summary file(s)."
                if results
                else "No completed activity days need memory catch-up."
            ),
        }

    def claim_absence_prompt(self, prompt: str) -> str:
        """Return an absence prompt once per local day and record delivery."""

        clean = prompt.strip()
        if not clean:
            return ""
        state = self.state()
        today = _today()
        if state.get("last_absence_prompt_date") == today:
            return ""
        state["last_absence_prompt_date"] = today
        self.save_state(state)
        return clean

    def _summarize_journal(self, source_text: str, *, period: str, period_key: str) -> str:
        if not has_api_key():
            provider = get_settings().provider
            raise RuntimeError(
                f"No API key is configured for {provider}; source data remains unchanged."
            )
        system = (
            "You are Sofi's memory summarizer. Create a structured, inspectable memory summary. "
            "Do not invent. Mark interpretations as interpretations. Preserve emotionally and practically important details. "
            "Treat claims made by the assistant inside the source as historical statements, not automatically as current facts. "
            "Do not repeat a historical limitation as current when the present architecture contradicts it. "
            "This summary records memory; it does not create or recommend core-file proposals. "
            "Do not ignore failed interactions, tool/path problems, user frustration, confusion, impatience, or times Sofi left the user hanging."
        )
        policy = self.policy()
        current_context = {
            "timezone": get_settings().timezone,
            "about_you": self.store.read_yaml("about-you.yaml"),
            "soul": self.store.read_yaml("soul.yaml"),
            "memory_policy": policy,
            "pending_reminders": ReminderService(self.store).list(status="pending"),
        }
        user = (
            f"Period: {period}\n"
            f"Period key: {period_key}\n\n"
            f"Current canonical context:\n{current_context}\n\n"
            "Source memory:\n"
            f"{source_text[-25000:]}\n\n"
            "Role-aware rules:\n"
            "- Every substantive bullet must be labeled [shared], [role: general], or [role: <name>].\n"
            "- Shared means useful across roles. Role means useful mainly while that role is active.\n"
            "- A fact may appear in both scopes only when the source supports both uses.\n"
            "- End with role-specific carry-forward subsections for every role present in the source.\n\n"
            "Write Markdown with these headings:\n"
            "# <Daily or Weekly> Memory Summary - <period>\n"
            "## Main Topics\n"
            "## Decisions\n"
            "## Explicit Things To Remember\n"
            "## User Facts And Preferences\n"
            "## Active Threads And Reminders\n"
            "## Emotional Tone And Subjective Observations\n"
            "## Failed Interactions And Repair Notes\n"
            "## Open Loops And Questions\n"
            "## What To Carry Forward\n"
            "## Role-Specific Carry-Forward\n"
            "When an earlier problem has since been repaired, describe it as historical rather than an active limitation.\n"
        )
        try:
            summary = complete_text(system=system, user=user, max_tokens=1600, temperature=0.1)
        except Exception as exc:
            raise RuntimeError(f"Summary model call failed: {str(exc)[:300]}") from exc
        if not summary.strip() or "## Main Topics" not in summary:
            raise RuntimeError("Summary model returned an empty or malformed document.")
        return summary

    def _conversation_for_day(self, date_text: str) -> str:
        rows = self.store.conversation_history(limit=None)
        selected = []
        for row in rows:
            local_day = _timestamp_local_date(str(row.get("created_at") or ""))
            if local_day and local_day.isoformat() == date_text:
                selected.append(row)
        return "\n".join(
            f"[{row.get('created_at','')}] [role={row.get('active_role') or 'general'}] "
            f"{row.get('role')}: {row.get('content')}"
            for row in selected[-80:]
        )

    def _filter_journal_for_role(self, text: str, role: str) -> str:
        clean_role = role.strip()
        if not clean_role:
            return text
        chunks = re.split(r"(?=^## )", text, flags=re.MULTILINE)
        kept = []
        for chunk in chunks:
            if not chunk.startswith("## "):
                kept.append(chunk)
                continue
            is_role = f"- role: {clean_role}" in chunk
            is_shared = "- scope: universal" in chunk or "- scope: both" in chunk
            is_legacy_general = "- role: general" in chunk and "- scope:" not in chunk
            if is_role or is_shared or is_legacy_general:
                kept.append(chunk)
        return "".join(kept)

    def _maybe_update_policy_from_memory_text(self, text: str, *, source: str) -> None:
        lowered = text.lower()
        if "summary" not in lowered and "summaries" not in lowered:
            return
        if "emotional tone" in lowered:
            self.update_memory_policy(
                summary_priority="emotional tone",
                note=text,
                source=source,
            )

    def _date_to_week_key(self, date_text: str) -> str:
        try:
            day = datetime.fromisoformat(date_text)
        except ValueError:
            return ""
        return _week_key(day)

    def _render_proposals_markdown(self, proposals: List[Dict[str, Any]]) -> str:
        lines = ["# Memory Proposals", ""]
        if not proposals:
            lines.append("No proposals yet.")
            return "\n".join(lines) + "\n"
        for item in proposals:
            lines.extend(
                [
                    f"## {item.get('id')} - {item.get('status', 'pending')}",
                    "",
                    f"- target: `{item.get('target_file')}` / `{item.get('target_section')}`",
                    f"- change_type: {item.get('change_type')}",
                    f"- confidence: {item.get('confidence')}",
                    f"- source: {item.get('source')}",
                    f"- role_context: {item.get('role_context') or 'general'}",
                    f"- memory_scope: {item.get('memory_scope') or 'universal'}",
                    f"- created_at: {item.get('created_at')}",
                    f"- reviewed_at: {item.get('reviewed_at')}",
                    f"- applied_at: {item.get('applied_at')}",
                    f"- applied_by: {item.get('applied_by')}",
                    "",
                    "Proposal:",
                    "",
                    str(item.get("proposal") or ""),
                    "",
                    "Rationale:",
                    "",
                    str(item.get("rationale") or ""),
                    "",
                    "Evidence:",
                ]
            )
            evidence = item.get("evidence") or []
            if evidence:
                for ev in evidence:
                    lines.append(f"- {ev}")
            else:
                lines.append("- none")
            lines.append("")
        return "\n".join(lines) + "\n"
