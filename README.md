# DigiSone AI Studio

DigiSone AI Studio is a modular multi-agent AI production platform.

## Implemented foundation

- FastAPI API service and health endpoint.
- Ten specialist prompt profiles with engine routing.
- Async specialist task orchestration, persisted task states, and explicit execution traces.
- SQLite task persistence.
- Explicit allow-listed text tools with strict Pydantic input validation; no arbitrary shell or Python execution.
- Local development provider and OpenAI-compatible chat-completions provider.
- Sequential primary/fallback provider routing with bounded HTTP timeouts and sanitized provider failures.
- Environment validation, production API-key minimum length, and HTTPS enforcement for remote provider endpoints.
- Docker configuration, tests, and GitHub Actions CI.

**Honest status:** Remote LLM-backed specialist prompts can generate structured text deliverables when a provider is configured. The local provider is a development stub, not an LLM. The ten engines are specialist prompt workflows, not complete media-production pipelines. There is no actual video rendering, audio synthesis, image generation, app deployment, 3D rendering, telephony, or autonomous campaign execution yet. MCP remote discovery/execution, durable background workers, tenant isolation, rate limiting, schema migrations, and production operational hardening remain unfinished. This is not production-ready.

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
- `GET /v1/tasks` — recent tasks (limit 1–100)
- `GET /v1/tools` — list allow-listed tools
- `POST /v1/tools/call` — execute a validated built-in tool
- `POST /v1/chat` — invoke configured chat provider

Protected endpoints require `X-API-Key` outside development, or whenever an API key is configured. Before exposing the service, set `APP_ENV=production` and a random `API_KEY` of at least 32 characters.

## Provider configuration

Set `LLM_PROVIDER=openai-compatible`, `OPENAI_COMPATIBLE_BASE_URL`, `OPENAI_COMPATIBLE_API_KEY`, and `OPENAI_COMPATIBLE_MODEL`. Remote provider URLs must use HTTPS; plain HTTP is permitted only for localhost development. Optionally set `LLM_FALLBACK_PROVIDER=local`. Provider exceptions are deliberately sanitized before they reach API responses or task records. Never commit secrets.

## Tests

```bash
pytest
python -m compileall -q app tests
```

## Remaining milestones

Implement real media and software production integrations, MCP-compatible remote tool discovery behind explicit server/tool allow-lists, durable queue workers, tenant-scoped authorization, rate limits, schema migrations, structured observability, and provider integration tests. Do not represent planned functionality as shipped until verified.

This repository is dedicated exclusively to DigiSone AI Studio.
