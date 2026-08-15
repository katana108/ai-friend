from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

SRC_ROOT = Path(__file__).resolve().parents[2]
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_friend.adapters.streamlit_adapter import StreamlitAdapter
from ai_friend.config import get_settings, has_api_key
from ai_friend.core.agent_loop import AgentLoop
from ai_friend.genesis.session import GenesisSession
from ai_friend.learning.inbox import LearningInboxService
from ai_friend.memory.reminders import ReminderService
from ai_friend.memory.service import MemoryService
from ai_friend.storage.local_store import LocalStore
from ai_friend.tools.google_workspace import GoogleWorkspaceConnector
from ai_friend.tools.local_tools import LocalToolbox
from ai_friend.tools.registry import FIRST_STACK


st.set_page_config(page_title="AI Friend", layout="wide")


def get_store() -> LocalStore:
    settings = get_settings()
    return LocalStore(settings.data_path, settings.user_id)


def render_header(store: LocalStore) -> None:
    settings = get_settings()
    st.title("AI Friend")
    st.caption("Clean AI Friend framework: one friend, many roles, no legacy Slack runtime.")
    st.info(
        f"Code repo: `{settings.project_root}`\n\n"
        f"Private data: `{store.user_dir}`\n\n"
        f"Provider: `{settings.provider}`\n\n"
        f"Model: `{settings.model}`\n\n"
        f"API key configured: `{has_api_key()}`"
    )


def render_startup_memory_status(store: LocalStore) -> None:
    """Run catch-up and insert one-time startup context into the conversation."""

    key = "startup_memory_catchup"
    if key not in st.session_state:
        with st.spinner("Checking for missed memory summaries..."):
            st.session_state[key] = MemoryService(store).startup_catchup()
    result = st.session_state[key]
    if result.get("failures"):
        st.warning("Memory catch-up found activity but could not summarize all of it.")
    message_key = "startup_conversation_messages"
    if message_key not in st.session_state:
        memory = MemoryService(store)
        settings = get_settings()
        today = datetime.now(ZoneInfo(settings.timezone)).date().isoformat()
        parts = []
        absence = memory.claim_absence_prompt(str(result.get("absence_prompt") or ""))
        if absence:
            parts.append(absence)
        reminders = ReminderService(store).claim_due_message(today)
        if reminders:
            parts.append(reminders)
        if parts:
            store.append_message("assistant", "\n\n".join(parts))
        st.session_state[message_key] = True


def render_conversation(store: LocalStore) -> None:
    st.subheader("Conversation")

    adapter = StreamlitAdapter(store)
    active_role = adapter.select_active_role()

    incoming = adapter.read_chat_input(active_role=active_role)
    if incoming:
        settings = get_settings()
        today = datetime.now(ZoneInfo(settings.timezone)).date().isoformat()
        due_reminders = ReminderService(store).claim_due_message(today)
        if due_reminders:
            store.append_message("assistant", due_reminders)
        streamed_parts = []
        stream_placeholder = st.empty()

        def show_text(delta: str) -> None:
            streamed_parts.append(delta)
            stream_placeholder.markdown("".join(streamed_parts) + "▌")

        with st.spinner("Thinking / using tools..."):
            reply = AgentLoop(store).handle(incoming, on_text=show_text)
        if streamed_parts:
            stream_placeholder.markdown("".join(streamed_parts))
        st.session_state["last_tool_traces"] = reply.tool_traces
        st.session_state["last_turn_timings"] = reply.metadata.get("timings", {})
        st.rerun()

    st.divider()
    st.caption("Newest messages first.")
    adapter.render_history(limit=30, newest_first=True)

    if st.button("Clear local conversation log"):
        store.clear_conversation()
        st.rerun()


def render_genesis(store: LocalStore) -> None:
    st.subheader("Genesis")
    st.caption("Build soul, constitution, about-you, and optional role files.")
    session = GenesisSession(store)
    state = session.load_state()

    cols = st.columns(2)
    if cols[0].button("Start / continue Genesis"):
        state = session.start()
        st.rerun()
    if cols[1].button("Reset Genesis draft"):
        state = session.reset()
        st.rerun()

    if state.get("status") == "not_started":
        st.info("Start Genesis to begin building the friend.")
        return

    progress = session.progress(state)
    st.progress(progress["fraction"], text=f"{progress['done']} / {progress['total']} questions")

    question = session.current_question(state)
    result = st.session_state.get("genesis_result")
    if result:
        if result.get("ok"):
            st.success(result.get("message", "Saved."))
        else:
            st.warning(result.get("message", "Not saved."))

    if question is None:
        st.success("Genesis question pass is complete. Review the draft, then write files.")
        if st.button("Write Genesis files"):
            st.session_state["genesis_result"] = session.finalize()
            st.rerun()
    else:
        st.caption(f"Writing: {question.target_file} · Section: {question.phase}")
        st.markdown(f"### {question.title}")
        st.markdown(question.prompt)
        answer = st.text_area("Your answer", key=f"answer-{question.question_id}", height=150)
        prev_col, save_col, skip_col = st.columns(3)
        if prev_col.button("Previous answer", key=f"previous-{question.question_id}"):
            st.session_state["genesis_result"] = session.previous_question()
            st.rerun()
        if save_col.button("Save answer and next", key=f"save-{question.question_id}"):
            st.session_state["genesis_result"] = session.answer_current(answer)
            st.rerun()
        if skip_col.button("Skip", key=f"skip-{question.question_id}"):
            st.session_state["genesis_result"] = session.skip_current()
            st.rerun()

    with st.expander("Draft preview", expanded=False):
        st.markdown(session.render_preview(session.load_state()))
        if st.button("Rebuild draft from saved answers"):
            st.session_state["genesis_result"] = session.rebuild_draft_from_answers()
            st.rerun()


def render_files(store: LocalStore) -> None:
    st.subheader("Private Files")

    role_files = []
    roles_dir = store.path("roles")
    if roles_dir.exists():
        role_files = [f"roles/{path.name}" for path in sorted(roles_dir.glob("*.md"))]
        role_file_set = set(role_files)
        for path in sorted(roles_dir.glob("*.yaml")):
            markdown_twin = f"roles/{path.stem}.md"
            if markdown_twin not in role_file_set:
                role_files.append(f"roles/{path.name}")

    files = [
        "soul.md",
        "constitution.md",
        "about-you.md",
        "learning/learner-model.md",
        *role_files,
        "conversation/log.jsonl",
    ]

    for relative in files:
        path = store.path(relative)
        with st.expander(relative, expanded=False):
            if path.exists():
                language = "json" if relative.endswith(".jsonl") else "markdown"
                st.code(path.read_text(encoding="utf-8")[:12000], language=language)
            else:
                st.caption("Not created yet.")


def render_learning(store: LocalStore) -> None:
    st.subheader("Sofico Learning")
    st.caption("Stage 1: weekly learning integration foundations. Spaced repetition is Stage 2.")
    service = LearningInboxService(store)
    st.info(f"Learning inbox: `{service.store.path(service.inbox_dir)}`")

    if st.button("Scan learning inbox"):
        with st.spinner("Hashing and validating inbox files without moving them..."):
            st.session_state["learning_scan"] = service.scan()
        st.rerun()

    scan = st.session_state.get("learning_scan") or service.latest_scan()
    if scan:
        batch = scan.get("batch", {})
        items = batch.get("items", []) if isinstance(batch, dict) else []
        st.markdown(f"**Latest preview:** {len(items)} supported item(s)")
        st.caption("No files were moved and no folders were created.")
        for item in items:
            with st.expander(str(item.get("relative_path") or "Inbox item"), expanded=False):
                st.json(item)
        if scan.get("duplicates"):
            with st.expander("Duplicate candidates", expanded=True):
                st.json(scan["duplicates"])
        if scan.get("validation") or scan.get("skipped"):
            with st.expander("Validation and skipped files", expanded=True):
                st.json({"validation": scan.get("validation", []), "skipped": scan.get("skipped", [])})

    st.markdown("### Weekly Integration")
    readiness = service.catalog_summary()
    st.json(readiness)
    if readiness["weekly_integration_ready"]:
        st.caption("Approved packages exist. The conversational integration runner is the next phase.")
    else:
        st.caption("No approved study packages yet. Phase 3 will add placement approval and importing.")


def render_memory(store: LocalStore) -> None:
    st.subheader("Memory")
    st.caption("Manual memory controls. Nothing rewrites core files without approval.")
    memory = MemoryService(store)

    result = st.session_state.get("memory_result")
    if result:
        if result.get("ok"):
            st.success(result.get("message", "Memory action completed."))
        else:
            st.warning(result.get("message", "Memory action did not complete."))
        with st.expander("Last memory action details", expanded=False):
            st.json(result)

    st.markdown("### Manual Actions")
    role_names = [""] + store.role_names()
    active_role = st.selectbox(
        "Role context for the quick memory note",
        role_names,
        format_func=lambda value: "general" if not value else value,
        key="memory_active_role",
    )
    col_a, col_b = st.columns(2)
    if col_a.button("Run daily summary"):
        with st.spinner("Writing daily memory summary..."):
            st.session_state["memory_result"] = memory.run_daily_summary()
        st.rerun()
    if col_b.button("Run weekly summary"):
        with st.spinner("Writing weekly memory summary..."):
            st.session_state["memory_result"] = memory.run_weekly_summary()
        st.rerun()

    st.markdown("### Quick Memory Note")
    quick_note = st.text_area(
        "Append directly to today's journal",
        key="quick_memory_note",
        height=100,
        placeholder="Remember this...",
    )
    if st.button("Append memory note"):
        if quick_note.strip():
            path = memory.remember_this(
                quick_note,
                role=active_role,
                scope="role" if active_role else "universal",
                source="manual_button",
            )
            st.session_state["memory_result"] = {"ok": True, "message": "Memory note appended.", "path": path}
        else:
            st.session_state["memory_result"] = {"ok": False, "message": "Write a note first."}
        st.rerun()

    st.markdown("### Pending Proposals")
    pending = [item for item in memory.proposals() if item.get("status") == "pending"]
    if not pending:
        st.caption("No pending proposals.")
    grouped_targets = sorted({item.get("target_file", "unknown") for item in pending})
    for target in grouped_targets:
        st.markdown(f"**{target}**")
        for item in [proposal for proposal in pending if proposal.get("target_file") == target]:
            proposal_id = item.get("id", "")
            with st.expander(f"{proposal_id} ({item.get('change_type')}, {item.get('confidence')})", expanded=False):
                st.markdown(item.get("proposal", ""))
                st.caption(item.get("rationale", ""))
                st.json(item)
                approve_col, reject_col = st.columns(2)
                if approve_col.button("Approve", key=f"approve-{proposal_id}"):
                    st.session_state["memory_result"] = memory.approve_proposal(proposal_id)
                    st.rerun()
                if reject_col.button("Reject", key=f"reject-{proposal_id}"):
                    st.session_state["memory_result"] = memory.reject_proposal(proposal_id)
                    st.rerun()

    with st.expander("Reviewed proposal archive", expanded=False):
        reviewed = [item for item in memory.proposals() if item.get("status") != "pending"]
        if not reviewed:
            st.caption("No reviewed proposals yet.")
        for item in reviewed[-20:]:
            st.markdown(
                f"- `{item.get('id')}` {item.get('status')} -> `{item.get('target_file')}` "
                f"at `{item.get('reviewed_at')}`"
            )

    st.markdown("### Reminders")
    pending_reminders = ReminderService(store).list(status="pending")
    if not pending_reminders:
        st.caption("No pending reminders.")
    for reminder in pending_reminders:
        reminder_id = str(reminder.get("id") or "")
        st.markdown(f"**{reminder.get('due_date')}** - {reminder.get('text')}")
        complete_col, cancel_col = st.columns(2)
        if complete_col.button("Complete", key=f"complete-{reminder_id}"):
            st.session_state["memory_result"] = ReminderService(store).complete(reminder_id)
            st.rerun()
        if cancel_col.button("Cancel", key=f"cancel-{reminder_id}"):
            st.session_state["memory_result"] = ReminderService(store).cancel(reminder_id)
            st.rerun()

    st.markdown("### Summary Archive")
    archive_col_a, archive_col_b = st.columns(2)
    with archive_col_a:
        st.markdown("**Daily**")
        for item in memory.summary_archive("daily"):
            st.caption(f"{item['name']} - {item['updated_at']}")
    with archive_col_b:
        st.markdown("**Weekly**")
        for item in memory.summary_archive("weekly"):
            st.caption(f"{item['name']} - {item['updated_at']}")

    st.markdown("### Memory Files")
    today = memory.journal_path_for_date()
    current_week = datetime.now().isocalendar()
    week_key = f"{current_week.year}-W{current_week.week:02d}"
    memory_files = [
        today,
        "memory/policy.yaml",
        "memory/reminders.yaml",
        "memory/open-questions.md",
        f"memory/summaries/daily/{today.rsplit('/', 1)[-1]}",
        f"memory/summaries/weekly/{week_key}.md",
        "memory/state.yaml",
    ]
    for relative in memory_files:
        path = store.path(relative)
        with st.expander(relative, expanded=False):
            if path.exists():
                language = "yaml" if path.suffix in {".yaml", ".yml"} else "markdown"
                st.code(path.read_text(encoding="utf-8", errors="replace")[:16000], language=language)
            else:
                st.caption("Not created yet.")


def render_tools() -> None:
    st.subheader("Tools")
    st.caption("Tools are model-visible capabilities with explicit Python implementations.")
    google = GoogleWorkspaceConnector()
    google_status = google.status()
    with st.expander("Google Workspace", expanded=not google_status["ready"]):
        st.json(google_status)
        if st.button("Authorize Google in browser"):
            st.session_state["google_auth_result"] = google.authorize()
            st.rerun()
        if "google_auth_result" in st.session_state:
            st.info(st.session_state["google_auth_result"])

    traces = st.session_state.get("last_tool_traces", [])
    if traces:
        with st.expander("Last tool calls", expanded=False):
            for trace in traces:
                st.markdown(f"**{trace.name}** - {trace.duration_ms} ms")
                st.json({"input": trace.input, "result_preview": trace.result_preview})

    timings = st.session_state.get("last_turn_timings", {})
    if timings:
        with st.expander("Last turn latency", expanded=False):
            st.json(timings)

    st.markdown("### Active Tool Schemas")
    store = get_store()
    for schema in LocalToolbox(store).schemas():
        st.markdown(f"- **{schema.name}** ({schema.access}): {schema.description}")

    st.markdown("### First Stack")
    for tool in FIRST_STACK:
        st.markdown(f"- **{tool.name}** ({tool.access}, {tool.status}): {tool.purpose}")


def main() -> None:
    store = get_store()
    render_header(store)
    render_startup_memory_status(store)

    main_col, side_col = st.columns([2, 1], gap="large")
    with main_col:
        render_conversation(store)
    with side_col:
        tabs = st.tabs(["Genesis", "Memory", "Learning", "Files", "Tools"])
        with tabs[0]:
            render_genesis(store)
        with tabs[1]:
            render_memory(store)
        with tabs[2]:
            render_learning(store)
        with tabs[3]:
            render_files(store)
        with tabs[4]:
            render_tools()


if __name__ == "__main__":
    main()
