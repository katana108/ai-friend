# AI Friend Memory Plan

Date: 2026-06-25

Purpose: design Step 3 memory for the clean `ai-friend` framework.

Memory is separate from Step 4 self-modification. Memory records, retrieves,
summarizes, and proposes. Self-modification later decides how Sofi changes
because of what memory shows.

## Core Principle

Own the diary even if you rent the brain.

The LLM can be swapped. The memory should remain local, plain-text where
possible, inspectable, and portable.

## Current Core Files

These are loaded into runtime context every normal turn:

- `soul.yaml`: Sofi's identity, values, voice, temperament.
- `constitution.yaml`: hard limits, ethics, privacy, action boundaries.
- `about-you.yaml`: user's durable profile.
- `roles/<active-role>.yaml`: the currently selected role, such as learning,
  research, creative, or wellness.
- `learning/learner-model.yaml`: educational evidence loaded only when Sofico
  is active.
- The latest bounded daily and weekly summaries: continuity without loading
  the complete journal.

The journal is not loaded whole. It is searched or summarized.

## Memory Layers

```mermaid
flowchart TD
    Turn["Conversation turn"] --> Log["conversation/log.jsonl<br/>raw transcript"]
    Turn --> Trigger["Memory trigger<br/>remember this / daily catch-up"]

    Trigger --> Journal["memory/journal/YYYY-MM-DD.md<br/>append-only daily memory"]
    Journal --> OpenQ["memory/open-questions.md"]
    Journal --> Daily["memory/summaries/daily/YYYY-MM-DD.md"]
    Daily --> Weekly["memory/summaries/weekly/YYYY-WW.md"]
    Weekly --> Monthly["memory/summaries/monthly/YYYY-MM.md"]

    Turn --> Proposals["memory/proposals.yaml + .md<br/>explicit canonical changes"]

    Proposals --> Review["Streamlit approve / reject"]
    Review --> Core["soul.yaml<br/>about-you.yaml<br/>learning/learner-model.yaml<br/>roles/*.yaml<br/>memory/policy.yaml"]

    Human["Human-only edit"] --> Constitution["constitution.yaml"]

    Core --> Runtime["runtime context"]
    Daily --> Runtime
    Weekly --> Runtime
```

## Step 3A: Skeleton Memory

Build this first.

### Files

- `memory/journal/YYYY-MM-DD.md`: append-only daily journal.
- `memory/open-questions.md`: unresolved questions and threads.
- `memory/proposals.yaml`: machine-readable proposal queue.
- `memory/proposals.md`: human-readable proposal queue.
- `memory/summaries/daily/YYYY-MM-DD.md`: daily summary.
- `memory/summaries/weekly/YYYY-WW.md`: weekly summary.
- `memory/summaries/monthly/YYYY-MM.md`: monthly summary scaffold.
- `memory/state.yaml`: last run timestamps and scheduling state.

### Triggers

- Manual button: run memory update now.
- Natural language: "remember this" appends immediately to today's journal.
- Natural language: "remember this about me" appends to journal and creates a
  proposed update for `about-you.yaml`.
- Daily catch-up: implemented. On Streamlit startup, summarize completed days
  that contain activity but do not yet have a daily summary. Empty days do not
  produce invented summaries.

### Scheduling

Local Streamlit cannot execute code while the computer/app is asleep. A true
midnight run needs an always-on process.

MVP behavior:

- Manual buttons run daily and weekly memory updates.
- Startup catch-up runs once per Streamlit browser session.
- If the last recorded conversation day was at least two days ago, show an
  absence prompt asking what happened while Sofi and the user were apart.
- Session finalization is intentionally removed; daily summary is the only
  conversation-consolidation pass.

Retention policy:

- Keep daily journals immediately available for 30 days.
- After monthly summaries exist and are verified, move older journals into a
  monthly archive rather than deleting them.
- Daily, weekly, and monthly summaries remain permanently available.

Future always-on options:

- macOS `launchd` job on the user's machine.
- Small local background daemon.
- Cloud deployment.
- External scheduler such as GitHub Actions or a hosted cron.

### Summary Prompts

Summaries need explicit prompts. Do not rely on the model to "just know" what
matters.

Daily summary should extract:

- Main topics discussed.
- Decisions made.
- Things the user explicitly asked Sofi to remember.
- New facts about the user.
- Preferences about interaction style, pacing, roles, or tools.
- Emotional tone and subjective observations, marked as interpretation with
  evidence and confidence.
- Open loops and questions.
- Possible proposals for core-file updates.
- Failed interactions, tool/path problems, confusing loops, user frustration,
  impatience, and moments where Sofi left the user hanging.

Weekly summary should extract:

- Recurring patterns across daily summaries.
- Stable user preferences versus one-off moments.
- Repeated frustrations or needs.
- Role-specific learning/research/creative/wellness patterns.
- Candidate updates to `about-you.yaml`, `soul.yaml`, or role files.
- Conflicts or contradictions to review manually.

Monthly summary is Step 3B unless needed earlier.

### Subjective Observations

Subjective observations are allowed in Step 3A, but must be labeled:

- observation
- evidence
- confidence
- "do not treat as fact"

Example:

```text
Sofi's observation: Anna seemed frustrated when tool setup became vague.
Evidence: she asked for direct instructions and rejected half-solutions.
Confidence: medium.
Use as a cue to be clearer; do not treat as a fixed trait.
```

Step 4 can later use these observations for self-modeling and dreaming.

### Proposal Rules

Proposals do not silently rewrite core files.

Each proposal should include:

- `id`
- `created_at`
- `target_file`
- `target_section`
- `change_type`
- `proposal`
- `rationale`
- `evidence`
- `confidence`
- `role_context`
- `memory_scope`: universal / role / both
- `status`: pending / approved / rejected
- `reviewed_at`

Approval buttons update YAML and Markdown twins when both exist.

## Memory Policy

Memory policy is stored separately from memory content:

- `memory/policy.yaml`

This file defines what summaries should preserve. It answers "what kind of
things should Sofi notice?" rather than "what happened today?"

Current baseline priorities:

- factual decisions
- explicit things the user asked Sofi to remember
- user preferences
- emotional tone
- frustration or confusion
- failed interactions and tool/path problems
- open loops

When the user says something like "memory summaries should preserve emotional
tone," Sofi should update memory policy, not only append a journal note.

## Step 3B: Advanced Memory

Build after Step 3A is testable.

- Semantic search / embeddings over journal entries.
- Salience scoring for journal entries and proposals.
- Conflict detection between new proposals and existing core files.
- Role-specific memory views over one universal memory stream. Implemented in
  the Sofico role revision: journal and conversation entries carry role
  metadata, summaries preserve role scope, and runtime context loads bounded
  recent summaries.
- Better weekly and monthly consolidation.
- More robust idle/session-end detection.
- Optional always-on scheduler.

Knowledge graph export is intentionally removed from Step 3B for now.

## Open Questions

- Should monthly summaries ship in Step 3A as a scaffold only, or wait until
  weekly summaries are useful?
- Journal archiving remains disabled until monthly summaries are implemented
  and verified.
- Whether a generated `memory/brief.yaml` adds enough value beyond bounded
  recent summaries remains an open optimization question.

## Boundary With Sofico Learning Integration

Sofico's Weekly Learning Integration is documented in
`docs/learning-system-plan.md`. It is a learning workflow, not a replacement for
Sofi's autobiographical conversation memory.

- General memory preserves relationship context, user facts, emotional tone,
  decisions, and open conversational loops.
- The learning library preserves source material, study packages, concepts,
  tags, and provenance.
- Weekly Integration creates a summary-of-summaries across that week's approved
  learning sources and a conversation about recall, meaning, connections, and
  application.
- Weekly learning syntheses live under `learning/integration/weekly/`, not under
  `memory/summaries/`.
- Monthly learning integration should consume weekly learning syntheses, while
  monthly autobiographical memory remains a separate future process.
- Candidate review questions from Weekly Integration require human approval and
  belong to Stage 2 of the learning system.

This separation prevents the same material from being summarized into multiple
competing sources of truth while still allowing Sofi's general memory to note
that a learning session happened and how the learner experienced it.
