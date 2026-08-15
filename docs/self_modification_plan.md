# AI Friend Self-Modification And Dreaming Plan

Date: 2026-06-26

Purpose: define the bridge from Step 3 memory into Step 4 self-modification
and dreaming.

The current priority is not full dreaming yet. First we need to make the
memory/proposal/update architecture solid, testable, and safe.

## Core Principle

Memory and dreaming are the same reflective machine pointed at different
targets:

- Memory asks: what happened, what do I know about the user, and what should be
  proposed for `about-you.yaml`?
- Self-modification asks: what have I learned about how I should be, and what
  should be proposed for `soul.yaml` or `roles/*.yaml`?
- Dreaming asks: what patterns, open questions, and unexpected connections
  arise from memory and self-reflection?

`constitution.yaml` is human-only for now. The agent may read it as a boundary,
but it must not propose or apply edits to it.

## Current Architecture

```mermaid
flowchart TD
    Chat["Conversation"] --> Log["conversation/log.jsonl"]
    Chat --> Tools["Model-visible tools"]

    Tools --> Journal["memory/journal/YYYY-MM-DD.md"]
    Tools --> Summary["memory/summaries/daily + weekly"]
    Tools --> Policy["memory/policy.yaml"]
    Tools --> Proposals["memory/proposals.yaml"]

    Proposals --> Review["Streamlit approve / reject"]
    Review --> Core["Core files"]

    Core --> Soul["soul.yaml"]
    Core --> User["about-you.yaml"]
    Core --> Roles["roles/*.yaml"]
    Constitution["constitution.yaml<br/>human-only"] --> Runtime["Runtime context"]

    Soul --> Runtime
    User --> Runtime
    Roles --> Runtime
    Runtime --> Chat
```

## Step 1: Architecture Solidification

This is what we build now, before dreaming.

Goal: make memory, proposals, approval, and self-update work as one coherent
system.

### Step 1.1 Strengthen Proposal Routing

Sofi should create pending proposals, not only conversational answers, when the
user asks indirectly:

- "What could you add to memory about me?"
- "What did you learn about me from this?"
- "What should you remember from this?"
- "What should change about you?"
- "You should improve this behavior."
- "This should be part of your self-understanding."

Routing targets:

- user/about-me material -> `about-you.yaml`
- Sofi/persona/self material -> `soul.yaml`
- role-specific behavior -> `roles/<active-role>.yaml`
- memory-summary rules -> `memory/policy.yaml`
- hard limits / ethics / security -> refuse automatic proposal and say this is
  human-only constitution territory

### Step 1.2 Lock Constitution

`constitution.yaml` becomes human-only.

The agent may:

- read it as a boundary
- cite it when refusing or asking permission

The agent may not:

- create proposals targeting it
- apply proposals to it
- dream changes to it

If a conversation suggests a constitution change, Sofi should say:

```text
This touches constitution-level rules. I can summarize the issue, but you need
to edit constitution.yaml manually.
```

### Step 1.3 Improve Proposal Types

Proposal categories:

- `user_model_update` -> `about-you.yaml`
- `soul_update` -> `soul.yaml`
- `role_update` -> `roles/*.yaml`
- `memory_policy_update` -> `memory/policy.yaml`

Each proposal should include:

- id
- created_at
- target_file
- target_section
- change_type
- proposal
- rationale
- evidence
- confidence
- source
- status
- reviewed_at
- applied_at
- applied_by

### Step 1.4 Click-To-Apply With Audit

Approval remains click-to-apply in Streamlit for testing.

When a proposal is approved:

- update the YAML target
- update the Markdown twin when it exists
- mark the proposal approved
- write `applied_at`
- write `applied_by: human_click`
- preserve evidence and rationale

### Step 1.5 Runtime Context

Load a tiny memory policy into runtime context so Sofi knows what memory should
preserve.

Do not load full memory every turn.

Runtime context should stay small:

- `soul.yaml`
- `constitution.yaml`
- `about-you.yaml`
- active role YAML
- `memory/policy.yaml`
- later: `memory/brief.yaml`

### Step 1.6 Git Tracking Checkpoint

At the end of Step 1, before Step 2 dreaming:

- inspect changed files
- confirm `.env` and private credentials are ignored
- commit the stable architecture pass
- optionally tag it as a checkpoint

Suggested checkpoint name:

```text
step1-memory-self-update-solid
```

This gives us a rollback point before adding dreaming.

### Step 1.7 Roles Pass

After Step 1, before Step 2, refine roles.

Likely role work:

- make role files more complete and less placeholder-like
- define what each role is allowed to remember/propose
- define role-specific update targets
- test learning/research/creative/wellness separately
- make sure role updates do not conflict with soul-level identity

## Step 2: Dreaming MVP

Build only after Step 1 and the roles pass are working.

Goal: one manual dream/reflection run that proposes changes but does not apply
them.

Likely shape:

- Manual button: `Run dream reflection`
- Reads recent journal, summaries, open questions, soul, about-you, active roles,
  and memory policy.
- Writes a dream review file.
- Creates pending proposals for `soul.yaml`, `about-you.yaml`, and/or
  `roles/*.yaml`.
- Does not write core files directly.
- Does not target `constitution.yaml`.

Dream files should probably live outside memory:

```text
dreams/YYYY-MM-DD.md
```

Exact location will be confirmed when Step 2 begins.

## Step 2 Deferred / Advanced

Not in first dreaming MVP:

- scheduling / cron
- three-phase sleep sweep
- semantic memory search
- salience scoring
- subject-object governance dial
- ZPD scoring
- protect-list auto-reject
- curiosity web research
- drift monitoring
- rollback command

These are Step 2B or later.

## Open Questions For Step 2

- Should dream files be one per run or one per day with multiple runs appended?
- Should dream proposals share `memory/proposals.yaml`, or have a separate
  `dreams/proposals.yaml` that syncs into the normal review queue?
- How much of `open-questions.md` should dreams be allowed to modify directly
  versus propose?
- What is the first safe volition level for dream proposals?
