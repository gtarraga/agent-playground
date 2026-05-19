# LangGraph Demo

Dead-simple FastAPI + LangGraph app for testing Langfuse.

What it does:

- loads system prompt from Langfuse prompt management
- runs one LangGraph node that calls an OpenAI-compatible chat endpoint
- sends LangChain/LangGraph traces to Langfuse via callback handler
- lets caller override inference `base_url`, `model`, and `api_key` per request
- serves a tiny HTML UI at `/`

## Default inference provider

Uses OpenCode Zen by default:

```text
OPENAI_BASE_URL=https://opencode.ai/zen/v1
OPENAI_MODEL=minimax-m2.5-free
```

`OPENAI_API_KEY` comes from local `.env` or Kubernetes secret.

Later LiteLLM swap:

```text
OPENAI_BASE_URL=http://litellm.<namespace>.svc.cluster.local:4000/v1
OPENAI_MODEL=<your-litellm-model-alias>
OPENAI_API_KEY=<litellm-key>
```

## Run locally

```bash
cp .env.example .env
# edit .env with real keys
uv sync
set -a; source .env; set +a
uv run uvicorn app.main:app --reload --port 8080
```

Open:

```text
http://localhost:8080
```

## Request

```bash
curl -X POST http://localhost:8080/chat \
  -H 'content-type: application/json' \
  -d '{"message":"Say hello in one sentence"}'
```

Override inference endpoint per request:

```bash
curl -X POST http://localhost:8080/chat \
  -H 'content-type: application/json' \
  -d '{
    "message":"Say hello",
    "base_url":"https://opencode.ai/zen/v1",
    "model":"minimax-m2.5-free",
    "api_key":"<key>"
  }'
```
