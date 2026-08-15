# Working Context

## 2026-06-18

Decision:

- Create a clean repo at `/Users/amikeda/ai-friend`.
- Keep private user data outside git at `/Users/amikeda/ai-friend-data/anna`.
- Do not import old `sofi-app`, Slack, `SoficoOnboardingFlow`, or legacy router/orchestrator code.
- Streamlit is the first interface, not the architecture.
- The app builds one AI friend with optional roles. The actual name comes from `soul.yaml`.

Initial scaffold:

- `GenesisSession` writes `soul.yaml`, `constitution.yaml`, `about-you.yaml`, and `roles/*.yaml`.
- `AgentLoop` reads context and replies directly. There is no semantic router.
- `ContextBuilder` reads only the new private files.
- Tool registry is a plan, not yet connected.

Validation:

- Python compile passed.
- Smoke test passed for Genesis state update.
- Streamlit runs at `http://localhost:8502`.
- Browser check confirmed the app says "Clean AI Friend framework" and does not show the old tutor opening.

Environment:

- `/Users/amikeda/ai-friend/.env` exists and is git-ignored.
- The restarted Streamlit process sees `ANTHROPIC_API_KEY`.
- Tiny API smoke test passed with the configured Sonnet model.

Update:

- Added a formal `StreamlitAdapter` so Streamlit is now a thin platform adapter.
- Added normalized `IncomingMessage` and `AgentReply` objects.
- Added LLM tool schemas and a read-only `LocalToolbox`.
- `AgentLoop` now supports a one-step Anthropic tool-calling round.
- Active tools:
  - `list_approved_roots`
  - `list_approved_files`
  - `search_approved_files`
  - `read_approved_file`
  - `inspect_document`
  - `suggest_library_location`
  - `list_roles`
  - `get_current_time`
  - `fetch_url`
  - `read_todo_source`
  - `read_calendar_source`
  - `create_review_card`
  - `list_due_review_cards`
  - `update_review_card_score`
  - `review_progress_summary`
- Memory-write tools remain intentionally unimplemented for tomorrow's memory pass.
- Approved roots configured:
  - `/Users/amikeda/ai-friend-data/anna`
  - `/Users/amikeda/Desktop/Athena`
  - `/Users/amikeda/Desktop/Papers`
- Safety filters refuse hidden/system files and likely secret files.
- Temporary tool-call smoke test passed: the model called `list_approved_roots`.

## 2026-06-19

Google integration pass:

- Moved the downloaded Google OAuth desktop client JSON into the private folder:
  `/Users/amikeda/ai-friend-data/anna/google/oauth_client.json`.
- Added read-only Google connector code:
  - `google_workspace_status`
  - `google_list_calendars`
  - `google_list_calendar_events`
  - `google_search_drive`
  - `google_read_drive_file`
- Added a Streamlit Tools-tab authorization button: `Authorize Google in browser`.
- Installed Google Python packages in the current Streamlit virtualenv.
- `token.json` is not created yet. The next user action is to open Streamlit,
  go to Tools -> Google Workspace, click `Authorize Google in browser`, and
  approve the consent screen.
- Current Google scopes are read-only:
  - Calendar list read
  - Calendar events read
  - Drive read

Design decision:

- Native Google OAuth tools are implemented first because they are easiest to
  debug locally.
- MCP remains a later backend option. The public Sofi tool names can stay stable
  even if the backend later changes from native Google APIs to Google Workspace MCP.

## 2026-06-25

Reliability and UI patch:

- Changed the Streamlit conversation panel so the message composer is above
  history and history renders newest-first.
- Added a visible `Thinking / using tools...` spinner around each agent turn.
- Tool exceptions are now converted into short model-readable failure messages
  instead of crashing the whole turn with raw tracebacks or long API URLs.
- Runtime/model exceptions now return a cleaner user-facing message:
  `I could not complete that turn...`.
- Local file listing no longer sorts entire recursive walks before returning,
  which reduces apparent freezes on large folders.
- Local file search now reports scan limits and skipped large text files.
- Direct document reading now caps very large PDF/DOCX files in synchronous chat
  and reads only requested characters for plain text files.

Remaining known issue:

- Streamlit execution is still synchronous. The spinner makes waiting visible,
  but true background jobs or streaming would be a later architecture upgrade.

## 2026-06-25

Memory planning pass:

- Added dedicated plan at `/Users/amikeda/ai-friend/docs/memory_plan.md`.
- Step 3 memory should be file-first, local, inspectable, and separate from
  Step 4 self-modification.
- Core runtime files are `soul.yaml`, `constitution.yaml`, `about-you.yaml`,
  and the active `roles/<role>.yaml`.
- Memory MVP should add:
  - append-only daily journal
  - open questions
  - daily summaries
  - weekly summaries
  - proposal queue
  - Streamlit Memory tab with approve/reject
  - missed-run catch-up when the app starts, after manual summaries are tested
- Local Streamlit cannot truly run while asleep. True midnight execution needs
  an always-on process such as `launchd`, a daemon, cloud deploy, or external
  scheduler. Startup catch-up now runs when Streamlit next opens; exact midnight
  execution remains future work.

Implementation update:

- Added `MemoryService`.
- Added Streamlit Memory tab.
- Added model-visible memory tools:
  - `remember_this`
  - `remember_this_about_user`
  - `read_recent_memory`
  - `search_memory_journal`
  - `add_open_memory_question`
  - `propose_core_update`
  - `list_memory_proposals`
- Manual controls now include:
  - `Run daily summary`
  - `Run weekly summary`
  - quick memory note append
  - proposal approve/reject
- Core-file proposal approval is restricted to `soul.yaml`, `about-you.yaml`,
  `roles/*.yaml`, and `memory/policy.yaml`. `constitution.yaml` is human-only.

## 2026-06-26

Memory/tool-loop repair pass:

- Fixed shallow tool loop. `AgentLoop` now allows up to 6 tool rounds and 20
  total tool calls before forcing a final text answer.
- Fixed blank response after successful tool use. If the model saves memory but
  returns no text, Sofi now falls back to a clear confirmation instead of
  `I did not get a text response from the model`.
- Added `memory/policy.yaml` for rules about what memory should preserve.
- Stored Anna's memory policy decision: summaries should preserve emotional
  tone, not only factual decisions.
- Added `update_memory_policy` tool for changing what Sofi remembers/summarizes,
  not just memory content.
- Daily summary reads the day's journal and conversation log directly.
- Summary prompts now explicitly require failed interactions, path/tool
  problems, confusion, impatience, frustration, and "left hanging" moments.
- Memory tab now shows proposal cards once and adds a summary archive list.

Self-modification planning pass:

- Added `/Users/amikeda/ai-friend/docs/self_modification_plan.md`.

## 2026-06-28

Memory and approved-update repair pass:

- Confirmed the first automatic-memory expectation did not match the code:
  fifteen-minute finalization was planned, and startup catch-up was scaffolded
  but not connected.
- Session and inactivity finalization were later removed; daily summary is the
  single consolidation pass.
- Connected startup catch-up to Streamlit. It summarizes only completed dates
  with real activity and no existing daily summary.
- Added an absence prompt when at least one full calendar day passed without a
  recorded conversation.
- Added an authoritative `Europe/Lisbon` runtime clock to every model turn.
- Replaced blind list-appending during proposal approval with explicit
  path-level operations:
  - `set` replaces canonical state.
  - `append_unique` adds genuinely cumulative material without exact duplicates.
- Proposal history remains append-only in `memory/proposals.yaml`; approved core
  files represent current canonical state.
- Cleaned duplicate aims and projects created by the previous list merge in
  Anna's `about-you.yaml` and readable Markdown twin.
- Removed session cursors after simplifying consolidation to daily summary only.
- Failed or malformed LLM summaries now return a visible error and preserve the
  original conversation log instead of writing raw transcript as memory.
- Corrected proposal-location guidance: proposals are reviewed in Streamlit's
  Memory tab and stored in `memory/proposals.yaml`; there is no
  `pending_proposals/` folder.
- Added nine memory regression tests; all pass, including fail-closed checks for
  malformed session and daily summaries.
- Live startup catch-up detected June 25 as an active unsummarized day and wrote
  `/Users/amikeda/ai-friend-data/anna/memory/summaries/daily/2026-06-25.md`.
  It correctly did not invent a June 27 summary.
- Catch-up summary prompts now receive current canonical context, restrict
  candidate targets to current files, and treat old assistant claims as
  historical statements rather than automatic current facts.
- Decision: do not build dreaming first.
- Current Step 1 is architecture solidification:
  - improve proposal routing for indirect memory/self-update requests
  - make `constitution.yaml` human-only
  - add clearer proposal categories and audit fields
  - keep Streamlit click-to-apply for testing
  - load `memory/policy.yaml` into runtime context
  - commit/tag a stable checkpoint before Step 2
- After Step 1, do a roles pass before dreaming.
- Step 2 will be manual dreaming/self-reflection:
  - propose only
  - no direct core-file writes
  - no constitution targets

## 2026-06-28 - Sofico Learning System Phase 1

- Confirmed naming: Sofi is the general AI friend; Sofico is the educational
  tutor role.
- Renamed the private and blueprint educational role from `learning` to
  `sofico`; Genesis tutor aliases now normalize to `sofico`.
- Added `docs/learning-system-plan.md` as the staged implementation contract.
- Added `blueprints/learning/study-package-template.md` for humans and external
  agents to produce one portable, validated study package.
- Created the private learning scaffold under
  `/Users/amikeda/ai-friend-data/anna/learning`.
- Created only the explicitly approved top-level topics: `ai` and `philosophy`.
- The target scheduler is FSRS, but no scheduler or parsing implementation was
  added in this phase.
  - dream files likely outside `memory/`, probably `dreams/YYYY-MM-DD.md`

Memory simplification and latency pass:

- Removed session finalization from code and UI. Daily summary is now the only
  conversation consolidation pass and reads the day's journal plus raw
  conversation directly.
- Session cursor fields were removed from active memory state.
- Added explicit emotional-tone fields for journal entries; interpretations
  include evidence and confidence.
- Added persistent `memory/reminders.yaml` plus create/list/complete/cancel tools.
- Due reminders are inserted as real assistant conversation messages at most
  once per Lisbon calendar day. The system checks at startup and before each
  submitted message, which also works when a browser tab remains open overnight.
- Replaced the persistent absence banner with a one-time assistant conversation
  message, so the user's answer has the correct conversational antecedent.
- Clarified canonical ownership:
  - `soul.yaml` contains Sofi's global voice and behavior.
  - `about-you.yaml` contains durable facts and characteristics about Anna.
  - role files inherit soul and contain overrides only.
- Renamed new `persona_update` proposals to `soul_update`.
- Invalid targets and slash-style operation paths are now refused before they
  can enter the proposal queue.
- Repaired Anna's canonical files: the latest emoji rule now lives once under
  `soul.yaml`, and the malformed root `/interaction_principles` key was removed.
- Added response streaming, per-turn timing metrics, a 6,000-character recent
  conversation budget, and a 45-second Anthropic inactivity timeout without
  automatic retry multiplication.
- A live three-word Anthropic streaming request remained stalled for more than
  two minutes and was terminated. This isolates provider/network latency as a
  major contributor independent of Sofi's tools and memory.
- The automated suite now contains 13 passing regression tests.
- Journal retention decision: keep 30 days hot; archive older journals only
  after monthly summaries exist and are verified. Current journal storage is
  only about 16 KB, so retention is a cleanliness policy, not an urgent disk
  constraint.

## 2026-07-04 - Side-Chat Handoff: Weekly Learning Integration

- The main thread does not automatically inherit side-chat messages; this
  checkpoint is the canonical handoff.
- Priority changed: build Sofico's Weekly Learning Integration before formal
  spaced repetition.
- The workflow is a conversational summary-of-summaries across papers, chat
  exports, notes, courses, articles, and transcripts gathered during the week.
- Add a learner-controlled inbox under private learning data. Sofico scans and
  analyzes it, but moves files and creates folders only after human approval.
- Approved decisions:
  - approved inbox items are moved, not copied
  - small related notes may be grouped into one package
  - the Sunday conversation has no fixed duration and continues until Anna stops
  - candidate review questions require approval
  - selecting a topic includes descendants
  - review and catalog updates may be automatic after package approval
- Weekly conversation behavior should vary naturally: remind or explain, ask
  retrieval and reflection questions, discover cross-source connections, link
  material to Anna's work, clarify uncertainty, and identify follow-up research.
- Save weekly output under `learning/integration/weekly/YYYY-Www.md`; later
  monthly integration should synthesize verified weekly files.
- Add a Sunday reminder to repeat the process. Start with a manual Weekly
  Integration action; automation comes later.
- Spaced repetition, FSRS scheduling, and progress tracking are Stage 2.
- Updated detailed plan: `docs/learning-system-plan.md`.
- General-memory boundary documented in `docs/memory_plan.md`; learning
  syntheses must not be stored as competing autobiographical memory summaries.
- Next implementation target in the main thread: Phase 2 topic/package/inbox
  models, then Learning Inbox and confirmed placement.

## 2026-07-04 - Weekly Learning Integration Phase 2

- Implemented typed Python models for source metadata, study packages, review
  question candidates, topic proposals, inbox items, ingestion batches, and
  weekly integration records.
- Added field-level, human-readable validation. Review questions without
  grounded answers are rejected as review candidates.
- Added stable SHA-256-based document IDs, normalized question IDs, inbox item
  IDs, exact checksum duplicate detection, and conservative likely-title
  duplicate detection.
- Added `LearningInboxService` with private `learning/inbox`, `staging`, and
  integration directories.
- Added read-only ingestion preview: supported files are hashed and recorded in
  `learning/staging/inbox-scan.yaml`; nothing is moved and no topic folder is
  created.
- Added a Streamlit Learning tab plus model-visible `scan_learning_inbox` and
  `learning_catalog_status` tools.
- Phase 3 remains responsible for topic suggestions, approval controls,
  grouping, folder creation, and moving approved sources.
- Spaced repetition, review scheduling, and FSRS remain untouched Stage 2 work.
- Added provider-neutral configuration. Fireworks uses its official
  Anthropic-compatible endpoint so the existing streaming and tool loop remain
  intact. Initial Kimi model: `accounts/fireworks/models/kimi-k2p6`.
- Private `.env` now selects Fireworks and `accounts/fireworks/models/kimi-k2p6`.
  `FIREWORKS_API_KEY` is still blank, so model calls intentionally remain
  unavailable until Anna adds the key.
- A clean Streamlit process using the new configuration runs at
  `http://localhost:8504`.
- Legacy prototype spaced-repetition schemas were removed from the active tool
  registry. Their implementation file remains reference-only until Stage 2
  introduces the approved FSRS-backed design.
- Automated suite: 23 tests passing.

Kimi K2.6 activation:

- Switched Fireworks model from Kimi K2.5 to
  `accounts/fireworks/models/kimi-k2p6`.
- Kept the Anthropic key in private `.env` as an inactive rollback option;
  `AI_FRIEND_PROVIDER=fireworks` ensures only the Fireworks key is used.
- Verified Fireworks text generation through Sofi's provider wrapper in about
  1.5 seconds.
- Verified Fireworks function calling in under one second; Kimi emitted the
  requested tool call with the correct argument.
- Kimi K2.6 used its tiny smoke-test token budget for reasoning before producing
  a final answer. Added `AI_FRIEND_REASONING_MODE=disabled` for normal turns and
  verified the clean final response `Kimi 2.6 ready`.
- Future Weekly Integration may opt into reasoning selectively rather than
  imposing reasoning latency on every conversational turn.

## 2026-07-04 - Sofico Role And Role-Aware Memory

Decision:

- Sofico is Sofi wearing an educational role, not a separate identity.
- Skip a separate Sofico onboarding pass. Build Anna's initial role and learner
  files from approved conversation decisions, then let them evolve through
  interaction.
- Keep one shared memory stream. Label entries with `role` and `scope` rather
  than creating isolated role memories.

Implementation:

- Replaced the sparse private Sofico scaffold with a stable teaching policy.
- Added `learning/learner-model.yaml` and a readable Markdown twin for evolving
  educational evidence about Anna.
- Added a generic learner-model blueprint.
- Conversation rows now preserve `active_role`.
- Journal entries and open questions now preserve role scope as `universal`,
  `role`, or `both`.
- Daily and weekly summary prompts now label shared and role-specific material.
- The runtime loads bounded recent daily and weekly summaries; Sofico also
  loads the learner model.
- Educational learner-model proposals are approved through the existing Memory
  tab. Universal discoveries continue to target `about-you.yaml`.
- Created private design inbox:
  `/Users/amikeda/ai-friend-data/anna/role-design/sofico/inbox`.

Validation:

- Full suite passes: 28 tests.
- Regression coverage includes role leakage, shared-memory visibility,
  conversation role provenance, learner-model proposal approval, and Sofico
  runtime context.
