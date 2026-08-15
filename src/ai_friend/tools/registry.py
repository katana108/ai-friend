from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class ToolSpec:
    """One planned tool with permissions."""

    name: str
    purpose: str
    access: str
    status: str = "planned"


@dataclass(frozen=True)
class ToolSchema:
    """A model-visible tool description.

    The schema is the menu card. The implementation that actually does the
    work lives in the runtime/toolbox.
    """

    name: str
    description: str
    input_schema: Dict[str, Any]
    access: str

    def for_anthropic(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }


FIRST_STACK: List[ToolSpec] = [
    ToolSpec("approved_filesystem", "Read allowlisted local folders and uploaded documents.", "read-only", "active"),
    ToolSpec("document_parser", "Parse PDFs, Markdown, text, docx, and metadata.", "read-only", "active"),
    ToolSpec("personal_librarian", "Suggest folders and graph-ready metadata.", "read-only", "active"),
    ToolSpec("spaced_repetition", "Create review state and schedule it with FSRS.", "local write", "stage-2"),
    ToolSpec("web_fetch", "Fetch and summarize a specific URL.", "read-only", "active"),
    ToolSpec("web_search", "Research public web sources.", "read-only", "planned"),
    ToolSpec("calendar_read", "Read calendar context for planning and reminders.", "read-only", "planned"),
    ToolSpec("todo_read", "Read task lists without changing them.", "read-only", "planned"),
    ToolSpec("notebooklm_bridge", "Import/export NotebookLM artifacts.", "read-only", "planned"),
    ToolSpec("obsidian_bridge", "Read Obsidian vault notes and backlinks.", "read-only", "planned"),
    ToolSpec("knowledge_graph", "Write graph-ready manifests and later sync to Neo4j.", "local write", "planned"),
]


ACTIVE_TOOL_SCHEMAS: List[ToolSchema] = [
    ToolSchema(
        name="list_approved_roots",
        description=(
            "List the local folders this friend is allowed to read. "
            "Use this before browsing local files."
        ),
        access="read-only",
        input_schema={"type": "object", "properties": {}, "required": []},
    ),
    ToolSchema(
        name="list_approved_files",
        description=(
            "List files in approved local folders. Sensitive filenames are hidden. "
            "Use root_id='all' to search all approved roots."
        ),
        access="read-only",
        input_schema={
            "type": "object",
            "properties": {
                "root_id": {
                    "type": "string",
                    "description": "Approved root id, such as private, athena, papers, or all.",
                },
                "max_depth": {
                    "type": "integer",
                    "description": "Maximum folder depth to list. Default 3.",
                },
                "extensions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional file extensions such as .md, .pdf, .docx.",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of files to return.",
                },
            },
            "required": [],
        },
    ),
    ToolSchema(
        name="search_approved_files",
        description=(
            "Search filenames and small text previews inside approved local folders. "
            "Use this to find relevant notes, papers, or artifacts before reading them."
        ),
        access="read-only",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query."},
                "root_id": {"type": "string", "description": "Approved root id or all."},
                "max_results": {"type": "integer", "description": "Maximum matches to return."},
            },
            "required": ["query"],
        },
    ),
    ToolSchema(
        name="read_approved_file",
        description=(
            "Read one safe file from an approved local folder. "
            "Can read text, Markdown, YAML, JSON, CSV, PDF, and DOCX files."
        ),
        access="read-only",
        input_schema={
            "type": "object",
            "properties": {
                "root_id": {
                    "type": "string",
                    "description": "Approved root id, such as private, athena, or papers.",
                },
                "path": {"type": "string", "description": "Relative path inside the root."},
                "max_chars": {"type": "integer", "description": "Maximum characters to return."},
            },
            "required": ["root_id", "path"],
        },
    ),
    ToolSchema(
        name="inspect_document",
        description=(
            "Inspect a document and return metadata, excerpt, and graph-ready fields. "
            "Use this for papers, study notes, and library organization."
        ),
        access="read-only",
        input_schema={
            "type": "object",
            "properties": {
                "root_id": {"type": "string", "description": "Approved root id."},
                "path": {"type": "string", "description": "Relative path inside the root."},
            },
            "required": ["root_id", "path"],
        },
    ),
    ToolSchema(
        name="suggest_library_location",
        description=(
            "Suggest where a document might belong inside an approved library folder. "
            "This does not move or write the file."
        ),
        access="read-only",
        input_schema={
            "type": "object",
            "properties": {
                "root_id": {"type": "string", "description": "Approved root id."},
                "path": {"type": "string", "description": "Relative path inside the root."},
                "library_root_id": {
                    "type": "string",
                    "description": "Approved root whose folders should be considered, default athena.",
                },
            },
            "required": ["root_id", "path"],
        },
    ),
    ToolSchema(
        name="list_roles",
        description="List role files currently available for this friend.",
        access="read-only",
        input_schema={"type": "object", "properties": {}, "required": []},
    ),
    ToolSchema(
        name="get_current_time",
        description="Return the current local timestamp for date-aware replies.",
        access="read-only",
        input_schema={"type": "object", "properties": {}, "required": []},
    ),
    ToolSchema(
        name="fetch_url",
        description=(
            "Fetch the text of a specific public URL. Use this when the user gives a link. "
            "This is not a general web search tool."
        ),
        access="read-only",
        input_schema={
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "max_chars": {"type": "integer"},
            },
            "required": ["url"],
        },
    ),
    ToolSchema(
        name="read_todo_source",
        description=(
            "Read a configured local to-do source if AI_FRIEND_TODO_PATH is set. "
            "Returns a setup message when not configured."
        ),
        access="read-only",
        input_schema={"type": "object", "properties": {}, "required": []},
    ),
    ToolSchema(
        name="read_calendar_source",
        description=(
            "Read a configured local calendar/export source if AI_FRIEND_CALENDAR_PATH is set. "
            "Returns a setup message when not configured."
        ),
        access="read-only",
        input_schema={"type": "object", "properties": {}, "required": []},
    ),
    ToolSchema(
        name="google_workspace_status",
        description="Check whether Google OAuth and read-only Google tools are configured.",
        access="read-only",
        input_schema={"type": "object", "properties": {}, "required": []},
    ),
    ToolSchema(
        name="google_list_calendars",
        description="List Google calendars available to the authorized account.",
        access="read-only",
        input_schema={"type": "object", "properties": {}, "required": []},
    ),
    ToolSchema(
        name="google_list_calendar_events",
        description=(
            "List upcoming Google Calendar events. Use when the user asks about schedule, "
            "availability, meetings, or planning."
        ),
        access="read-only",
        input_schema={
            "type": "object",
            "properties": {
                "calendar_id": {
                    "type": "string",
                    "description": "Calendar id, default primary.",
                },
                "days_ahead": {
                    "type": "integer",
                    "description": "How many days ahead to read, default 14, max 90.",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum events to return, default 20, max 50.",
                },
            },
            "required": [],
        },
    ),
    ToolSchema(
        name="google_search_drive",
        description=(
            "Search Google Drive by filename and indexed text. Use when the user asks "
            "about Google Drive documents, NotebookLM source files, or cloud files."
        ),
        access="read-only",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Drive search query."},
                "max_results": {"type": "integer", "description": "Maximum files to return."},
            },
            "required": ["query"],
        },
    ),
    ToolSchema(
        name="google_read_drive_file",
        description=(
            "Read text content from a Google Drive file by file id. For Google Docs, "
            "exports plain text. For uploaded files, downloads text-like content."
        ),
        access="read-only",
        input_schema={
            "type": "object",
            "properties": {
                "file_id": {"type": "string", "description": "Google Drive file id."},
                "max_chars": {"type": "integer", "description": "Maximum characters to return."},
            },
            "required": ["file_id"],
        },
    ),
    ToolSchema(
        name="remember_this",
        description=(
            "Append something the user explicitly asked to remember into the memory journal. "
            "Use when the user says remember this, keep this in memory, note this, or similar."
        ),
        access="local-write",
        input_schema={
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "The memory text to append."},
                "role": {"type": "string", "description": "Optional active role context."},
                "scope": {
                    "type": "string",
                    "enum": ["universal", "role", "both"],
                    "description": "Whether this memory matters across roles, mainly to one role, or both.",
                },
                "emotional_tone": {"type": "string", "description": "Optional emotional tone, explicitly marked as interpretation."},
                "emotion_evidence": {"type": "string", "description": "Evidence for the emotional-tone interpretation."},
                "confidence": {"type": "string", "enum": ["", "low", "medium", "high"]},
            },
            "required": ["text"],
        },
    ),
    ToolSchema(
        name="remember_this_about_user",
        description=(
            "Append an explicit user-profile memory to the journal and create a pending "
            "about-you.yaml proposal. Use only for durable facts or characteristics about "
            "the user. Do not use for instructions about how Sofi should speak or behave; "
            "those require propose_core_update targeting soul.yaml."
        ),
        access="local-write",
        input_schema={
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "The durable user-profile memory."},
                "role": {"type": "string", "description": "Optional active role context."},
            },
            "required": ["text"],
        },
    ),
    ToolSchema(
        name="read_recent_memory",
        description="Read recent memory journal entries. Use when recent continuity would help.",
        access="local-read",
        input_schema={
            "type": "object",
            "properties": {
                "days": {"type": "integer", "description": "Number of recent journal files to read."},
                "max_chars": {"type": "integer", "description": "Maximum characters to return."},
                "role": {
                    "type": "string",
                    "description": "Optional role filter; shared memories remain visible.",
                },
            },
            "required": [],
        },
    ),
    ToolSchema(
        name="search_memory_journal",
        description="Keyword-search memory journal, summaries, and open questions.",
        access="local-read",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Memory search query."},
                "max_results": {"type": "integer", "description": "Maximum matches to return."},
            },
            "required": ["query"],
        },
    ),
    ToolSchema(
        name="add_open_memory_question",
        description="Add an unresolved memory question or open thread for later reflection.",
        access="local-write",
        input_schema={
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "context": {"type": "string"},
                "role": {"type": "string", "description": "Optional role context."},
                "scope": {
                    "type": "string",
                    "enum": ["universal", "role", "both"],
                },
            },
            "required": ["question"],
        },
    ),
    ToolSchema(
        name="propose_core_update",
        description=(
            "Create a pending proposal to update a core file. This does not apply the change. "
            "Use soul.yaml for Sofi's global voice and behavior, about-you.yaml for facts "
            "about the user, learning/learner-model.yaml for educational evidence about how "
            "the user learns, and roles/<role>.yaml only for role-specific behavior overrides. "
            "Never target constitution.yaml; constitution changes are human-only."
        ),
        access="local-write",
        input_schema={
            "type": "object",
            "properties": {
                "target_file": {"type": "string"},
                "target_section": {"type": "string"},
                "change_type": {
                    "type": "string",
                    "description": (
                        "Use user_model_update, learner_model_update, soul_update, "
                        "role_update, or memory_policy_update."
                    ),
                },
                "proposal": {"type": "string"},
                "rationale": {"type": "string"},
                "evidence": {"type": "array", "items": {"type": "string"}},
                "confidence": {"type": "string"},
                "role_context": {
                    "type": "string",
                    "description": "Role in which the evidence arose, such as sofico.",
                },
                "memory_scope": {
                    "type": "string",
                    "enum": ["universal", "role", "both"],
                    "description": "Whether the proposed knowledge is universal, role-specific, or both.",
                },
                "patch": {"type": "object"},
                "operations": {
                    "type": "array",
                    "description": (
                        "Explicit path-level changes. Use set to replace canonical state and "
                        "append_unique only for cumulative notes or rules."
                    ),
                    "items": {
                        "type": "object",
                        "properties": {
                            "op": {"type": "string", "enum": ["set", "append_unique"]},
                            "path": {
                                "type": "string",
                                "description": "Dotted path such as style.emoji_usage. Never use /pointer/paths.",
                            },
                            "value": {},
                        },
                        "required": ["op", "path", "value"],
                    },
                },
            },
            "required": ["target_file", "proposal", "rationale"],
        },
    ),
    ToolSchema(
        name="list_memory_proposals",
        description="List memory proposals waiting for approval or rejection.",
        access="local-read",
        input_schema={"type": "object", "properties": {}, "required": []},
    ),
    ToolSchema(
        name="update_memory_policy",
        description=(
            "Update how Sofi should remember and summarize, not the content itself. "
            "Use when the user says what memory summaries should preserve or prioritize."
        ),
        access="local-write",
        input_schema={
            "type": "object",
            "properties": {
                "summary_priority": {
                    "type": "string",
                    "description": "A kind of information future summaries should preserve.",
                },
                "note": {
                    "type": "string",
                    "description": "The user's wording or rationale for this memory policy.",
                },
            },
            "required": [],
        },
    ),
    ToolSchema(
        name="create_reminder",
        description=(
            "Create a persistent local reminder when the user asks Sofi to ask, remind, "
            "or follow up on a future date. This is the alarm clock; journal notes alone "
            "cannot trigger future behavior."
        ),
        access="local-write",
        input_schema={
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "due_date": {"type": "string", "description": "Local date in YYYY-MM-DD format."},
                "context": {"type": "string"},
            },
            "required": ["text", "due_date"],
        },
    ),
    ToolSchema(
        name="list_reminders",
        description="List persistent reminders and their delivery/completion status.",
        access="local-read",
        input_schema={
            "type": "object",
            "properties": {"status": {"type": "string", "enum": ["pending", "completed", "cancelled", "all"]}},
            "required": [],
        },
    ),
    ToolSchema(
        name="complete_reminder",
        description="Mark a pending reminder complete when the user says it is done.",
        access="local-write",
        input_schema={
            "type": "object",
            "properties": {"reminder_id": {"type": "string"}},
            "required": ["reminder_id"],
        },
    ),
    ToolSchema(
        name="cancel_reminder",
        description="Cancel a pending reminder when the user no longer wants it.",
        access="local-write",
        input_schema={
            "type": "object",
            "properties": {"reminder_id": {"type": "string"}},
            "required": ["reminder_id"],
        },
    ),
    ToolSchema(
        name="scan_learning_inbox",
        description=(
            "Scan and hash supported files in the private Sofico learning inbox. "
            "Creates a staging preview and detects duplicates, but never moves files "
            "or creates topic folders."
        ),
        access="local-write",
        input_schema={
            "type": "object",
            "properties": {
                "max_items": {"type": "integer", "description": "Maximum inbox items to preview."},
            },
            "required": [],
        },
    ),
    ToolSchema(
        name="learning_catalog_status",
        description="Report approved learning topics, package count, and weekly-integration readiness.",
        access="local-read",
        input_schema={"type": "object", "properties": {}, "required": []},
    ),
]
