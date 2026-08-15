# Sofico Learning System Plan

Status: Phase 2 models and read-only inbox preview implemented

## Purpose

Sofi is the general AI friend. Sofico is Sofi's educational tutor role.

The learning system turns source material into inspectable study packages,
stores them in a confirmed topic hierarchy, schedules personalized review,
supports clarification during review, and derives progress from review history.

## Ownership Boundary

| Layer | Responsibility |
| --- | --- |
| Sofi core | File access, uploads, tool execution, stable IDs, and confirmation gates |
| Sofico role | Teaching policy, question generation, grading, clarification, review, and progress |
| Private learner data | Sources, study packages, schedules, review events, and learner progress |

The stable behavior/evidence split is:

- `roles/sofico.yaml`: how Sofico teaches.
- `learning/learner-model.yaml`: evolving evidence about how this user learns.
- `about-you.yaml`: universal user facts and preferences that can support every
  role.

Learning tools may be implemented in the shared runtime, but their educational
behavior is governed by Sofico and its learning policy.

## Data Flow

```mermaid
flowchart LR
    A[Original or prepared source] --> B[Inspect and validate]
    B --> C[Suggest topic path]
    C --> D{Human confirms}
    D -->|Change| C
    D -->|Approve| E[Study package]
    E --> F[Review state]
    F --> G[Review session]
    G --> H[Append review event]
    H --> I[FSRS schedule and progress]
```

## Private Data Layout

```text
learning/
  settings.yaml
  learner-model.yaml
  inbox/
  staging/
  library/
    _catalog.yaml
    ai/
      _topic.yaml
      <subtopic>/
        <source-slug>/
          original.<ext>
          study.md
          review.yaml
    philosophy/
      _topic.yaml
  review/
    events.jsonl
  integration/
    weekly/
    monthly/
```

Learner-model updates require a human-approved proposal. Each observation
should preserve evidence, confidence, and update time rather than turning one
session into a fixed learner trait.

Each source has one canonical folder. Tags and typed connections represent
cross-topic relationships without copying the source into multiple folders.

The learner places new material in `learning/inbox/`. Sofico analyzes inbox
items in staging, proposes destinations, and moves approved material into the
canonical library. Rejected or unresolved proposals remain in the inbox or
staging area; Sofico never silently relocates them.

## Source Types

### Original source

A paper, book chapter, article, post, transcript, or learner note that still
needs parsing.

### Prepared source

A study package created by a human or another agent. Sofico validates it against
the shared template before importing it.

In both cases, source metadata points to the original intellectual work. A
prepared package additionally records who prepared it and which instructions
were used.

## Folder Placement

1. Inspect title, authors, abstract or summary, key concepts, and suggested topics.
2. Compare them with existing `_topic.yaml` files and catalog metadata.
3. Propose one canonical topic path with a short reason and confidence.
4. Ask the learner to approve, choose another existing folder, or propose a new folder.
5. Create or write the package only after approval.

Initial approved top-level topics are `ai` and `philosophy`. New folders and
subfolders require confirmation before creation.

Selecting a folder for review includes its descendant folders by default.
Interleaving is limited to the selected folder and its descendants.

## Graph-Ready Metadata

Phase 1 metadata stays intentionally small:

- Stable document ID.
- Title, source type, authors, publication date, DOI or URL.
- Canonical topic path and aliases.
- Tags and key concepts.
- Related topics.
- Typed connections: `related_to`, `contrasts_with`, `supports`, `extends`,
  `example_of`, and `applies_to`.
- Source location for important claims and review questions.

This metadata can later map to document, person, concept, topic, and relation
nodes in a knowledge graph.

## Study Package

External agents receive one instruction/template document and return one
portable Markdown study package. They do not create personalized scheduling
state.

The package contains:

- Source and preparation metadata.
- Topic candidates, not a final local path.
- Summary and core claims.
- Key concepts and argument or process structure.
- Examples, connections, and optional open questions.
- Review questions and grounded answers.

Open questions are unresolved questions raised by the source or analysis. They
are not review questions unless a grounded answer exists.

## Weekly Learning Integration

Weekly Integration is the first practical learning workflow and comes before
formal spaced repetition. It is a conversational "summary of summaries" across
everything learned during the week.

### Weekly inbox pass

1. Scan the learner-controlled `learning/inbox/`.
2. Parse original sources and validate prepared study packages.
3. Detect exact and likely duplicates.
4. Extract source provenance, authors, dates, tags, key concepts, related
   topics, and candidate graph connections.
5. Suggest an existing topic path or a new folder with rationale and confidence.
6. Allow several small related notes to be grouped into one study package.
7. Show a preview and wait for human approval.
8. Move approved files into their canonical library package and update the
   catalog. Folder creation and movement happen only after approval.

### Sunday conversation

Sofico should offer a Sunday reminder to run Weekly Integration. The initial
workflow is manually started from the interface; scheduling can later use the
existing reminder service or an external always-on scheduler.

The conversation has no fixed duration. It continues until the learner chooses
to stop. Sofico should vary her behavior instead of presenting a rigid quiz:

- Briefly remind or explain when context has faded.
- Ask retrieval questions about central ideas and memorable examples.
- Ask what felt important, surprising, doubtful, or personally relevant.
- Help the learner articulate what they understood and what remains unclear.
- Propose connections between sources, marking inference, evidence, and
  confidence.
- Connect the week's material to the learner's active research, writing,
  projects, and existing library.
- Surface contradictions, recurring themes, and open questions.
- Propose follow-up research or material worth revisiting.

The session should be conversational: the learner can ask for clarification,
request an explanation, challenge a proposed connection, or change topic at any
time.

### Weekly output

Each completed session writes one inspectable synthesis under
`learning/integration/weekly/YYYY-Www.md` containing:

- Included sources and canonical links.
- Summary of the week's main ideas.
- What the learner recalled and understood.
- Difficult or unresolved areas.
- Interests, reactions, and subjective salience.
- Cross-source and project connections.
- Open questions and follow-up research.
- Candidate review questions.

Candidate review questions require explicit approval before entering the later
spaced-repetition system.

Monthly integration will later synthesize verified weekly integration files,
not repeatedly reread every raw source. This keeps context and cost bounded
while preserving links back to evidence.

## Question Profiles

### Conceptual profile

Used initially for AI and philosophy:

- Recall: terms, facts, and definitions.
- Explain: mechanisms, distinctions, and why or how.
- Apply: use a concept in a concrete situation.
- Connect: relate concepts, theories, or domains.

### Language profile

Used later for Portuguese:

- Recognition.
- Production.
- Cloze completion.
- Usage in context.

Technical and mathematical profiles are deferred until their requirements are
designed explicitly.

Question counts are adaptive:

- Short source: 6-10.
- Normal article or chapter: 12-20.
- Dense source: at most 25.
- Long books: split into chapters or logical sections first.

Coverage and atomicity matter more than filling a quota. Each question should
test one retrievable idea, have a grounded answer, and identify its source
location when available.

## Review Model

Review content and personal scheduling state are separate but connected by a
stable question ID.

The target scheduler is modern Anki-style FSRS. Review events preserve enough
history to recalculate scheduling later:

- Question ID and version.
- Timestamp and selected folder scope.
- Learner answer.
- Model assessment and explanation.
- Final learner-overridable rating: Again, Hard, Good, or Easy.
- Whether hints or clarification revealed the answer.
- Duration and resulting schedule state.

If Sofico reveals the answer while teaching, the question receives `Again` and
returns soon. A clarification that does not reveal the answer pauses grading and
returns to the same question.

Review events and scheduling updates are automatic after the learner has
approved importing the package.

## Question Lifecycle

Questions have only two persistent states:

- `active`: available for review.
- `archived`: retained for history but no longer scheduled.

A minor wording edit increments the question version and preserves review
history. A substantive change archives the old question and creates a new active
question with a fresh schedule.

## Progress

Progress is derived from review events rather than manually maintained prose.
Initial views should include:

- Due and overdue questions.
- Accuracy and retention by topic.
- Weak questions and concepts.
- Performance by question family.
- Clarification and hint frequency.
- Review workload and recent activity.

## Safety And Consistency Rules

- Never create a new topic folder without confirmation.
- Never overwrite an existing source or package silently.
- Detect duplicates before import.
- Validate prepared packages before saving.
- Preserve the original source and provenance.
- Write source, study package, catalog entry, and initial review state as one
  operation so partial imports do not remain behind.
- Keep private learning data outside Git.

## Implementation Phases

### Phase 1: Contract and scaffold

- [x] Confirm Sofi and Sofico naming.
- [x] Confirm private learning root.
- [x] Define source, package, review, and progress boundaries.
- [x] Define portable study-package instructions.
- [x] Create the approved `ai` and `philosophy` topic roots.
- [x] Verify role rename and scaffold integrity.

### Phase 2: Topic, package, and inbox models

- [x] Add typed Python models for source metadata, study packages, questions,
  topic proposals, inbox items, ingestion batches, and weekly integration.
- [x] Add validation with useful human-readable errors.
- [x] Add stable ID and duplicate-detection rules.

Implementation notes:

- Stable source IDs derive from SHA-256 content checksums, so exact copies keep
  the same document identity across folders.
- Question IDs derive from document ID, question family, and normalized prompt.
- Exact duplicates require identical checksums. Similar normalized titles are
  labelled only as likely duplicates and still require human review.
- `scan_learning_inbox` writes a staging manifest but never moves sources or
  creates topic folders.

### Phase 3: Learning Inbox and confirmed placement

- [ ] Add the learner-controlled `learning/inbox/` and staging manifest.
- [ ] Scan supported files without moving them.
- [ ] Inspect existing topic metadata.
- [ ] Suggest an existing or new topic path with confidence and rationale.
- [ ] Add Streamlit preview and approve/change controls.
- [ ] Group small related notes when useful.
- [ ] Create folders and move sources only after approval.

### Phase 4: Source ingestion

- [ ] Accept the portable Markdown format.
- [ ] Validate metadata, sections, questions, answers, and source locations.
- [ ] Parse PDF, Markdown, text, DOCX, chat exports, and transcript formats.
- [ ] Generate or normalize summaries, concepts, tags, and graph-ready metadata.
- [ ] Preview normalized output before import.
- [ ] Write the package, catalog entry, and initial review state atomically.

### Phase 5: Weekly Integration MVP

- [ ] Add a manual `Prepare weekly integration` action.
- [ ] Select the week's approved sources and build a bounded summary-of-summaries.
- [ ] Add a conversational integration session that can explain, remind, ask,
  connect, clarify, and continue until the learner stops.
- [ ] Link material to active projects and prior library topics.
- [ ] Save an inspectable weekly synthesis.
- [ ] Propose, but do not automatically activate, review questions.
- [ ] Offer a Sunday reminder to repeat the weekly process.

### Stage 2 - Phase 6: Question generation and review sessions

- [ ] Select the appropriate active question profile.
- [ ] Generate adaptive questions and validate them.
- [ ] Select due questions within a confirmed folder scope and descendants.
- [ ] Interleave subtopics and question families.
- [ ] Support answer, clarification, hint, skip, and stop actions.
- [ ] Grade conversationally and allow rating override.

### Stage 2 - Phase 7: FSRS and history

- [ ] Add an FSRS implementation behind an algorithm-neutral scheduler interface.
- [ ] Append every review event.
- [ ] Update personalized review state automatically.
- [ ] Test lapses, hints, answer reveals, edits, archives, and migrations.

### Stage 2 - Phase 8: Progress

- [ ] Add topic, concept, question-family, and workload views.
- [ ] Surface weak concepts and suggested next review scopes.
- [ ] Keep progress derivable from history.

### Phase 9: Later interoperability

- [ ] Portuguese language profile.
- [ ] Technical and mathematical profiles.
- [ ] Anki import/export.
- [ ] Athena migration.
- [ ] Knowledge-graph export and synchronization.
- [ ] Monthly integration synthesized from verified weekly files.
