# Tool Plan

Tools are now represented by model-visible schemas and Python implementations.
The first active set is deliberately read-only.

## Active tools

- `list_approved_roots`: list folders Sofi may read.
- `list_approved_files`: list files in approved folders.
- `search_approved_files`: search filenames and text previews in approved folders.
- `read_approved_file`: read safe text-like documents, PDFs, and DOCX files.
- `inspect_document`: return metadata, excerpt, and graph-ready fields.
- `suggest_library_location`: suggest where a document belongs without moving it.
- `list_roles`: show currently available role files.
- `get_current_time`: return the current local timestamp.
- `create_review_card`: create a local spaced-repetition card.
- `list_due_review_cards`: list cards due for review.
- `update_review_card_score`: update a card after recall practice.
- `review_progress_summary`: summarize local review progress.
- `fetch_url`: fetch a specific public URL.
- `read_todo_source`: read a configured local to-do file if one is set.
- `read_calendar_source`: read a configured local calendar/export file if one is set.
- `google_workspace_status`: check OAuth/client/token readiness.
- `google_list_calendars`: list calendars visible to the authorized Google account.
- `google_list_calendar_events`: list upcoming events from Google Calendar.
- `google_search_drive`: search Google Drive filenames and indexed text.
- `google_read_drive_file`: read/export Drive file text by file id.
- `remember_this`: append an explicit memory to the journal.
- `remember_this_about_user`: append an explicit user memory and propose an `about-you.yaml` update.
- `read_recent_memory`: read recent journal entries.
- `search_memory_journal`: keyword-search memory files.
- `add_open_memory_question`: add an unresolved memory question.
- `propose_core_update`: create a pending core-file update proposal.
- `list_memory_proposals`: list proposal queue.
- `update_memory_policy`: update what memory summaries should preserve or prioritize.

Approved roots now configured:

- `private`: `/Users/amikeda/ai-friend-data/anna`
- `athena`: `/Users/amikeda/Desktop/Athena`
- `papers`: `/Users/amikeda/Desktop/Papers`

Safety filters:

- Hidden/system files are skipped.
- Likely secret files are refused, including names containing `credential`, `secret`, `token`, `password`, `.env`, or key-like markers.

## First stack

- Scoped filesystem read: active.
- Specific URL fetch: active.
- Document parser: active for PDF, Markdown, text, YAML, JSON, CSV, DOCX.
- Calendar read: active only for a configured local/export file; native calendar connector still planned.
- To-do read: active only for a configured local file; native to-do connector still planned.
- Spaced repetition: active local store.
- Personal librarian: active suggestion/metadata tool.
- Manual memory: active local journal, summaries, and proposal queue.
- Memory policy: active local rules for what summaries should preserve.

The remaining first-stack tools are still planned where they require external
connectors, OAuth, or service-specific APIs.

## Second stack

- Google Drive read-only: active after Google browser authorization.
- Obsidian or Athena read integration.
- NotebookLM export/import helper.
- Calendar write with confirmation.
- To-do write with confirmation.
- GitHub for code/project partner role.
- Knowledge graph backend.
- Browser automation with confirmation.

## Permission rule

Read-only first. Local writes second. External writes only after explicit confirmation.
