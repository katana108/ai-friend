from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List
from zoneinfo import ZoneInfo

from ai_friend.config import get_settings
from ai_friend.learning.inbox import LearningInboxService
from ai_friend.memory.reminders import ReminderService
from ai_friend.memory.service import MemoryService
from ai_friend.storage.local_store import LocalStore

from .document_tools import inspect_document, read_document_text, suggest_folder
from .file_access import ApprovedFileAccess, DOCUMENT_EXTENSIONS, TEXT_EXTENSIONS
from .google_workspace import GoogleWorkspaceConnector
from .registry import ACTIVE_TOOL_SCHEMAS, ToolSchema
from .web_tools import fetch_url


class LocalToolbox:
    """Safe local tools available to the runtime.

    External tools are read-only unless explicitly named otherwise. Memory
    tools can write only scoped local memory/proposal files; core changes still
    require human approval.
    """

    def __init__(self, store: LocalStore):
        self.store = store
        self.file_access = ApprovedFileAccess(store)
        self.google = GoogleWorkspaceConnector()
        self.memory = MemoryService(store)
        self.reminders = ReminderService(store)
        self.learning = LearningInboxService(store)

    def schemas(self) -> List[ToolSchema]:
        return ACTIVE_TOOL_SCHEMAS

    def anthropic_tools(self) -> List[Dict[str, Any]]:
        return [schema.for_anthropic() for schema in self.schemas()]

    def run(self, name: str, tool_input: Dict[str, Any]) -> str:
        if name == "list_approved_roots":
            return self._list_approved_roots()
        if name == "list_approved_files":
            return self._list_approved_files(tool_input)
        if name == "search_approved_files":
            return self._search_approved_files(tool_input)
        if name == "read_approved_file":
            return self._read_approved_file(tool_input)
        if name == "inspect_document":
            return self._inspect_document(tool_input)
        if name == "suggest_library_location":
            return self._suggest_library_location(tool_input)
        if name == "list_roles":
            roles = self.store.role_names()
            return "No role files exist yet." if not roles else "\n".join(roles)
        if name == "get_current_time":
            return datetime.now(ZoneInfo("Europe/Lisbon")).isoformat(timespec="seconds")
        if name == "fetch_url":
            return fetch_url(
                str(tool_input.get("url") or ""),
                max_chars=int(tool_input.get("max_chars") or 12000),
            )
        if name == "read_todo_source":
            return self._read_configured_source("todo")
        if name == "read_calendar_source":
            return self._read_configured_source("calendar")
        if name == "google_workspace_status":
            return json.dumps(self.google.status(), indent=2)
        if name == "google_list_calendars":
            return self.google.list_calendars()
        if name == "google_list_calendar_events":
            return self.google.list_events(
                calendar_id=str(tool_input.get("calendar_id") or "primary"),
                days_ahead=int(tool_input.get("days_ahead") or 14),
                max_results=int(tool_input.get("max_results") or 20),
            )
        if name == "google_search_drive":
            return self.google.search_drive(
                query=str(tool_input.get("query") or ""),
                max_results=int(tool_input.get("max_results") or 10),
            )
        if name == "google_read_drive_file":
            return self.google.read_drive_file(
                file_id=str(tool_input.get("file_id") or ""),
                max_chars=int(tool_input.get("max_chars") or 12000),
            )
        if name == "remember_this":
            return self.memory.remember_this(
                str(tool_input.get("text") or ""),
                role=str(tool_input.get("role") or ""),
                scope=str(tool_input.get("scope") or "universal"),
                emotional_tone=str(tool_input.get("emotional_tone") or ""),
                emotion_evidence=str(tool_input.get("emotion_evidence") or ""),
                confidence=str(tool_input.get("confidence") or ""),
            )
        if name == "remember_this_about_user":
            return self.memory.remember_this_about_user(
                str(tool_input.get("text") or ""),
                role=str(tool_input.get("role") or ""),
            )
        if name == "read_recent_memory":
            return self.memory.read_recent_memory(
                days=int(tool_input.get("days") or 7),
                max_chars=int(tool_input.get("max_chars") or 20000),
                role=str(tool_input.get("role") or ""),
            )
        if name == "search_memory_journal":
            return self.memory.search_memory(
                str(tool_input.get("query") or ""),
                max_results=int(tool_input.get("max_results") or 20),
            )
        if name == "add_open_memory_question":
            return self.memory.add_open_question(
                str(tool_input.get("question") or ""),
                context=str(tool_input.get("context") or ""),
                role=str(tool_input.get("role") or ""),
                scope=str(tool_input.get("scope") or "universal"),
                source="tool",
            )
        if name == "propose_core_update":
            return json.dumps(
                self.memory.create_proposal(
                    target_file=str(tool_input.get("target_file") or ""),
                    target_section=str(tool_input.get("target_section") or ""),
                    change_type=str(tool_input.get("change_type") or "memory_proposal"),
                    proposal=str(tool_input.get("proposal") or ""),
                    rationale=str(tool_input.get("rationale") or ""),
                    evidence=[
                        str(item)
                        for item in tool_input.get("evidence", [])
                        if str(item).strip()
                    ]
                    if isinstance(tool_input.get("evidence"), list)
                    else [],
                    confidence=str(tool_input.get("confidence") or "medium"),
                    source="tool",
                    patch=tool_input.get("patch") if isinstance(tool_input.get("patch"), dict) else {},
                    operations=(
                        tool_input.get("operations")
                        if isinstance(tool_input.get("operations"), list)
                        else []
                    ),
                    role_context=str(tool_input.get("role_context") or ""),
                    memory_scope=str(tool_input.get("memory_scope") or "universal"),
                ),
                indent=2,
            )
        if name == "list_memory_proposals":
            return json.dumps(self.memory.proposals(), indent=2)
        if name == "update_memory_policy":
            return json.dumps(
                self.memory.update_memory_policy(
                    summary_priority=str(tool_input.get("summary_priority") or ""),
                    note=str(tool_input.get("note") or ""),
                    source="tool",
                ),
                indent=2,
            )
        if name == "create_reminder":
            return json.dumps(
                self.reminders.create(
                    text=str(tool_input.get("text") or ""),
                    due_date=str(tool_input.get("due_date") or ""),
                    context=str(tool_input.get("context") or ""),
                ),
                indent=2,
            )
        if name == "list_reminders":
            return json.dumps(
                self.reminders.list(status=str(tool_input.get("status") or "pending")),
                indent=2,
            )
        if name == "complete_reminder":
            return json.dumps(
                self.reminders.complete(str(tool_input.get("reminder_id") or "")),
                indent=2,
            )
        if name == "cancel_reminder":
            return json.dumps(
                self.reminders.cancel(str(tool_input.get("reminder_id") or "")),
                indent=2,
            )
        if name == "scan_learning_inbox":
            return json.dumps(
                self.learning.scan(max_items=int(tool_input.get("max_items") or 200)),
                indent=2,
            )
        if name == "learning_catalog_status":
            return json.dumps(self.learning.catalog_summary(), indent=2)
        return f"Unknown tool: {name}"

    def _list_approved_roots(self) -> str:
        rows = [
            {
                "root_id": root.root_id,
                "path": str(root.path),
                "description": root.description,
            }
            for root in self.file_access.roots()
        ]
        return json.dumps(rows, indent=2)

    def _list_approved_files(self, tool_input: Dict[str, Any]) -> str:
        max_results = int(tool_input.get("max_results") or 200)
        hits = self.file_access.list_files(
            root_id=str(tool_input.get("root_id") or "all"),
            max_depth=int(tool_input.get("max_depth") or 4),
            extensions=tool_input.get("extensions") or [],
            max_results=max_results,
        )
        if not hits:
            return "No matching files found."
        rows = [
            f"{hit.root_id}:{hit.relative_path} ({hit.suffix or 'no extension'}, {hit.size_bytes} bytes)"
            for hit in hits
        ]
        if len(hits) >= max(1, min(max_results, 1000)):
            rows.append(
                "\nLimit reached: showing only the first matching files. "
                "Ask for a narrower folder, extension, or search term."
            )
        return "\n".join(rows)

    def _search_approved_files(self, tool_input: Dict[str, Any]) -> str:
        query = str(tool_input.get("query") or "").strip().lower()
        if not query:
            return "Missing required query."
        max_results = max(1, min(int(tool_input.get("max_results") or 20), 80))
        root_id = str(tool_input.get("root_id") or "all")
        results: List[str] = []
        scanned = 0
        skipped_large_text = 0
        unreadable = 0
        for hit in self.file_access.list_files(
            root_id=root_id,
            max_depth=8,
            extensions=DOCUMENT_EXTENSIONS,
            max_results=1200,
        ):
            scanned += 1
            if len(results) >= max_results:
                break
            root = self.file_access.root_by_id(hit.root_id)
            if root is None:
                continue
            path = root.path / hit.relative_path
            name_match = query in hit.relative_path.lower()
            content_match = ""
            if hit.suffix in TEXT_EXTENSIONS:
                if hit.size_bytes > 750_000:
                    skipped_large_text += 1
                else:
                    try:
                        text = path.read_text(encoding="utf-8", errors="replace")
                    except OSError:
                        unreadable += 1
                        text = ""
                    idx = text.lower().find(query)
                    if idx >= 0:
                        start = max(0, idx - 160)
                        end = min(len(text), idx + 360)
                        content_match = text[start:end].replace("\n", " ")
            if name_match or content_match:
                preview = f" -- {content_match[:450]}" if content_match else ""
                results.append(f"{hit.root_id}:{hit.relative_path}{preview}")
        note = (
            f"\n\nSearch note: scanned up to {scanned} document files. "
            "PDF/DOCX files are searched by filename only in this fast path."
        )
        if skipped_large_text:
            note += f" Skipped content scan for {skipped_large_text} large text files."
        if unreadable:
            note += f" Could not read {unreadable} files."
        if len(results) >= max_results:
            note += " Result limit reached; ask for a narrower search if needed."
        return ("No matches found." if not results else "\n".join(results)) + note

    def _read_approved_file(self, tool_input: Dict[str, Any]) -> str:
        try:
            target = self.file_access.resolve_safe(
                str(tool_input.get("root_id") or ""),
                str(tool_input.get("path") or ""),
            )
        except ValueError as exc:
            return str(exc)
        if not target.exists() or not target.is_file():
            return f"File not found: {target.name}"
        if target.suffix.lower() not in DOCUMENT_EXTENSIONS:
            return f"Unsupported file type: {target.suffix}"
        return read_document_text(target, max_chars=int(tool_input.get("max_chars") or 12000))

    def _inspect_document(self, tool_input: Dict[str, Any]) -> str:
        try:
            target = self.file_access.resolve_safe(
                str(tool_input.get("root_id") or ""),
                str(tool_input.get("path") or ""),
            )
        except ValueError as exc:
            return str(exc)
        if not target.exists() or not target.is_file():
            return f"File not found: {target.name}"
        return json.dumps(inspect_document(target), indent=2)

    def _suggest_library_location(self, tool_input: Dict[str, Any]) -> str:
        try:
            target = self.file_access.resolve_safe(
                str(tool_input.get("root_id") or ""),
                str(tool_input.get("path") or ""),
            )
        except ValueError as exc:
            return str(exc)
        library_root_id = str(tool_input.get("library_root_id") or "athena")
        library_root = self.file_access.root_by_id(library_root_id)
        folders = []
        if library_root is not None:
            base = library_root.path.resolve()
            for path in base.rglob("*"):
                if len(folders) >= 300:
                    break
                if (
                    path.is_dir()
                    and len(path.relative_to(base).parts) <= 3
                    and not self.file_access.is_sensitive(path)
                    and not self.file_access.is_hidden_or_system(path, base)
                ):
                    folders.append(str(path.relative_to(base)))
        text = read_document_text(target, max_chars=8000)
        return json.dumps(suggest_folder(target, text, folders), indent=2)

    def _read_configured_source(self, source_type: str) -> str:
        settings = get_settings()
        path = settings.todo_path if source_type == "todo" else settings.calendar_path
        if path is None:
            env_name = "AI_FRIEND_TODO_PATH" if source_type == "todo" else "AI_FRIEND_CALENDAR_PATH"
            return f"{source_type} source is not configured. Set `{env_name}` in /Users/amikeda/ai-friend/.env."
        if not path.exists() or not path.is_file():
            return f"Configured {source_type} source does not exist: {path}"
        if self.file_access.is_sensitive(path):
            return "Refused: configured source looks sensitive."
        if path.suffix.lower() not in {".md", ".txt", ".json", ".jsonl", ".csv", ".ics"}:
            return f"Unsupported {source_type} source type: {path.suffix}"
        return path.read_text(encoding="utf-8", errors="replace")[:12000]
