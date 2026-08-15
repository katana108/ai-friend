# AI Friend Architecture

This is the clean framework. Old Slack/Sofico code is not imported.

```mermaid
flowchart TD
    subgraph UI["Interface"]
        ST["Streamlit"]
        FUTURE["Future adapters: Telegram, Slack, Discord"]
    end

    subgraph Runtime["Runtime"]
        AD["StreamlitAdapter"]
        LOOP["AgentLoop"]
        CTX["ContextBuilder"]
        TOOLS["LocalToolbox"]
    end

    subgraph Genesis["Genesis"]
        GS["GenesisSession"]
        Q["Question bank"]
    end

    subgraph Data["Private user data"]
        SOUL["soul.yaml"]
        CONST["constitution.yaml"]
        ABOUT["about-you.yaml"]
        ROLE["roles/*.yaml"]
        LEARNER["learning/learner-model.yaml"]
        LOG["conversation/log.jsonl"]
        MEM["memory/journal + summaries + proposals"]
        LEARN["learning/inbox + staging + library + integration"]
    end

    ST --> AD
    FUTURE -. "same message contract later" .-> AD
    AD --> LOOP
    ST --> GS
    GS --> Q
    GS --> Data
    LOOP --> CTX
    LOOP --> TOOLS
    CTX --> Data
    LOOP --> LOG
    TOOLS --> MEM
    TOOLS --> LEARN
```

## Role And Learner Boundary

Sofi is one agent. A role is a behavioral hat, not another autonomous identity.
The active role inherits `soul.yaml` and `constitution.yaml` and overrides only
what its own role file defines.

For Sofico:

- `roles/sofico.yaml` defines how Sofico teaches.
- `learning/learner-model.yaml` stores evolving evidence about how the user
  learns.
- `about-you.yaml` remains the universal user profile.

Learner-model and core-file changes are proposals until the human approves
them in Streamlit.

## Role-Aware Memory

```mermaid
flowchart LR
    Turn[Conversation turn] --> Log[Conversation log with active_role]
    Turn --> Journal[One shared journal]
    Journal --> Scope{Memory scope}
    Scope --> Shared[Universal]
    Scope --> Role[Role-specific]
    Shared --> Summary[Daily and weekly summaries]
    Role --> Summary
    Summary --> Runtime[Bounded recent runtime context]
    Runtime --> Active[Active role]
```

Memory entries use `role` and `scope` metadata. Scope is `universal`, `role`,
or `both`. Shared memories can support every role; role-specific memories are
primarily used by their matching role. This preserves one continuous Sofi
without making every role load every detail.

## Terms

- Agent loop: the small runtime path that receives a user message, reads context, calls the model, and stores the reply.
- Adapter: the translator between a platform and the normalized AI Friend message shape.
- Context builder: the part that decides what files are read into the model prompt.
- Genesis: the guided onboarding session that creates the durable files.
- Role: a mode or hat the same friend can wear, such as Sofico (educational tutor), creative, or wellness.
- Tool registry: a permission map for future tools.
- Tool schema: the model-visible description of a tool name, purpose, and input shape.
- Tool implementation: the Python code that actually does the work after the runtime permits it.
- Memory proposal: a pending suggested update to a core file. It is not applied until approved.

## Current rule

The new app should only import from `ai_friend.*`.

If a file imports from `sofi-app`, `slack_bot`, or old `SoficoOnboardingFlow`, that is a bug.

## Current Tool Boundary

Active tools are read-only:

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

Spaced-repetition tools are intentionally not exposed. Review scheduling and
FSRS are Stage 2; the earlier prototype implementation remains reference code
only.

Local memory tools are active:

- `remember_this`
- `remember_this_about_user`
- `read_recent_memory`
- `search_memory_journal`
- `add_open_memory_question`
- `propose_core_update`
- `list_memory_proposals`
- `create_reminder`
- `list_reminders`
- `complete_reminder`
- `cancel_reminder`

Learning integration foundation tools are active:

- `scan_learning_inbox` (preview and checksum only; never moves files)
- `learning_catalog_status`

Manual Streamlit memory controls are active:

- run daily summary
- run weekly summary
- approve/reject pending proposals
- complete/cancel reminders

Constitution rule:

- `constitution.yaml` is human-only for self-modification purposes.
- Sofi may read it as a boundary.
- Sofi should not propose or apply edits to it.

Approved proposal targets are `soul.yaml`, `about-you.yaml`,
`learning/learner-model.yaml`, `roles/*.yaml`, and `memory/policy.yaml`.

LLM provider boundary:

- `AI_FRIEND_PROVIDER=anthropic` uses Anthropic directly.
- `AI_FRIEND_PROVIDER=fireworks` uses Fireworks' Anthropic-compatible Messages
  endpoint, preserving streaming and local function calling.
- The Fireworks test model is `accounts/fireworks/models/kimi-k2p6`.
- Normal turns use `AI_FRIEND_REASONING_MODE=disabled` for lower latency;
  reasoning can later be enabled selectively for synthesis workflows.

Latency controls:

- Responses stream into Streamlit while the configured provider generates them.
- Recent conversation is bounded by a character budget rather than a fixed
  number of potentially huge messages.
- Each turn writes timing metrics to `runtime/turn_metrics.jsonl`.
- Provider calls use a 45-second inactivity timeout with automatic SDK retries
  disabled so one slow request is not silently multiplied.

Approved read roots:

- `private`: `/Users/amikeda/ai-friend-data/anna`
- `athena`: `/Users/amikeda/Desktop/Athena`
- `papers`: `/Users/amikeda/Desktop/Papers`
