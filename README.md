# DigiSone AI Studio

DigiSone AI Studio is a modular multi-agent AI production platform.

## Implemented foundation

- FastAPI API service and health endpoint.
- Ten specialist prompt profiles with engine routing for Video, Audio, Image, App, SEO, Deck, Market Intelligence, Growth, 3D, and Voice Agents.
- Async task orchestration, persisted task states, and explicit routing/execution trace entries.
- SQLite task persistence with transaction handling.
- Explicit allow-listed text tools with strict Pydantic input validation; no arbitrary shell or Python execution.
- Local development chat stub and OpenAI-compatible chat-completions provider.
- Configurable primary plus one fallback provider, sequential execution, request timeouts, and sanitized failure reporting.
- API-key gate, Docker configuration, tests, and GitHub Actions CI.

**Honest status:** remote LLM-backed specialist prompts can generate structured text deliverables when a provider is configured. The local provider only plans tasks and is not an LLM. The ten engines are specialist prompt workflows, not full media-production pipelines: there is no actual video rendering, audio synthesis, image generation, app deployment, 3D rendering, telephony, or autonomous campaign execution yet. MCP remote server discovery/execution, durable background workers, tenant isolation, rate limiting, migrations, and production hardening remain unfinished. This is not production-ready.

## Run locally

Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload
```

Open `http://localhost:8000/docs`.

## API

- `GET /health` — public health check
- `GET /v1/engines` — engine catalog
- `POST /v1/tasks` — route, execute the configured specialist prompt, and persist task state
- `GET /v1/tasks/{task_id}` — retrieve a task
- `GET /v1/tasks` — recent tasks
- `GET /v1/tools` — list allow-listed tools
- `POST /v1/tools/call` — execute a validated built-in tool
- `POST /v1/chat` — invoke configured chat provider

Protected endpoints require `X-API-Key` when `APP_ENV` is not `development`, or whenever a key is configured. Before exposing the service, set `APP_ENV=production` and a strong `API_KEY`.

## Provider configuration

Set `LLM_PROVIDER=openai-compatible`, `OPENAI_COMPATIBLE_BASE_URL`, `OPENAI_COMPATIBLE_API_KEY`, and `OPENAI_COMPATIBLE_MODEL`. Optionally set `LLM_FALLBACK_PROVIDER=local` or `openai-compatible` (a different provider configuration must be supplied if the primary and fallback need separate credentials; this initial router shares one OpenAI-compatible configuration). Fallback is limited to the configured primary and one fallback. Keep secrets in environment variables, never in Git.

## Tests

```bash
pytest
python -m compileall -q app tests
```

## Remaining milestones

Implement real media and software production integrations, MCP-compatible remote tool discovery behind explicit server/tool allow-lists, durable queue workers, tenant-scoped authorization, rate limits, schema migrations, structured observability, and provider integration tests. Do not represent planned functionality as shipped until verified.

This repository is dedicated exclusively to DigiSone AI Studio.
