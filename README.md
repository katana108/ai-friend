# AI Friend

Clean AI Friend framework: one AI friend, many roles, no Slack-era runtime.

This repo is intentionally separate from the old Sofico/Sofi repos. Old repos are reference material only. This app should not import from them.

## Shape

```mermaid
flowchart TD
    UI["Streamlit app"] --> LOOP["Agent loop"]
    UI --> GEN["Genesis onboarding"]

    GEN --> FILES["Private user files"]
    LOOP --> CTX["Context builder"]
    CTX --> FILES
    LOOP --> LLM["LLM"]

    FILES --> SOUL["soul.yaml"]
    FILES --> CONST["constitution.yaml"]
    FILES --> ABOUT["about-you.yaml"]
    FILES --> ROLES["roles/*.yaml"]
    FILES --> LOG["conversation/log.jsonl"]
```

## Local paths

- Code repo: `/Users/amikeda/ai-friend`
- Private data: `/Users/amikeda/ai-friend-data/anna`

## Run

Use an existing Python environment that has Streamlit, PyYAML, python-dotenv, and Anthropic installed, or create a new one later.

```bash
streamlit run /Users/amikeda/ai-friend/src/ai_friend/app/streamlit_app.py
```

If another app is already using port `8501`, run:

```bash
streamlit run /Users/amikeda/ai-friend/src/ai_friend/app/streamlit_app.py --server.port 8502
```

## Environment

Create `/Users/amikeda/ai-friend/.env` from `.env.example`.

Choose a provider in `.env`.

For Fireworks with Kimi:

```dotenv
AI_FRIEND_PROVIDER=fireworks
FIREWORKS_API_KEY=your-key-here
AI_FRIEND_API_BASE_URL=https://api.fireworks.ai/inference
AI_FRIEND_MODEL=accounts/fireworks/models/kimi-k2p6
AI_FRIEND_REASONING_MODE=disabled
```

Fireworks uses an Anthropic-compatible Messages endpoint, so Sofi keeps the
same streaming and tool-call architecture.

Normal conversation defaults to non-reasoning mode for lower latency and clean
final answers. Selective reasoning for weekly synthesis can be added separately.

Current approved read roots:

- `/Users/amikeda/Desktop/Athena`
- `/Users/amikeda/Desktop/Papers`

These are configured by `AI_FRIEND_READ_ROOTS`.
