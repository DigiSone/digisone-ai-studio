# DigiSone AI Studio

DigiSone AI Studio is a modular multi-agent AI production platform.

## Implemented foundation

- FastAPI API service and health endpoint.
- Ten specialist prompt profiles with engine routing and a versioned structured-output envelope (`digisone.specialist.v1`) that preserves raw model output and explicitly flags unstructured responses.
- Persistent SQLite-backed task queue with atomic worker claiming.
- Separate worker process; API submissions return HTTP 202 with a task ID and `queued` status.
- Task state and execution traces persist across API and worker processes.
- Stale-job recovery requeues only jobs older than the configured recovery window.
- SQLite WAL mode, busy timeout, schema-version tracking, and bounded recent-task listing.
- Built-in allow-listed text tools with strict Pydantic input validation; no arbitrary shell or Python execution.
- MCP-compatible JSON-RPC stdio server exposing only the built-in tool allow-list.
- Local development provider and OpenAI-compatible provider with bounded HTTP timeout and sanitized failures.
- Environment validation, production API-key minimum length, and HTTPS enforcement for remote provider endpoints.
- Docker Compose API + worker services, tests, and GitHub Actions CI.

**Honest status:** MCP stdio currently exposes only two built-in text tools; it does not discover arbitrary remote MCP servers. Remote LLM-backed specialist prompts can generate text deliverables when configured. The local provider is a development stub, not an LLM. The ten engines are specialist prompt workflows, not complete media-production pipelines. There is no actual video rendering, audio synthesis, image generation, app deployment, 3D rendering, telephony, or autonomous campaign execution yet. Tenant isolation, rate limiting, production operational hardening, and real media integrations remain unfinished. This is not production-ready.

## Run locally

Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload
```

Run the worker in a second terminal:

```bash
python -m app.worker
```

Run the MCP stdio server for an MCP client:

```bash
digisone-ai-mcp
```

Configure the MCP client to launch `digisone-ai-mcp` as a local stdio process in the project environment. It supports initialization, ping, tools/list, and tools/call. Only the two documented built-in text tools are exposed.

## Docker Compose

```bash
cp .env.example .env
docker compose up --build -d
docker compose logs -f api worker
```

Both services share the persistent `studio-data` volume. Recovery requeues only jobs whose last update exceeds the recovery window (default 300 seconds). Execution is at-least-once; integrations with external side effects must add idempotency keys before automatic retry is enabled.

## API

- `GET /health` — public health check
- `GET /v1/engines` — engine catalog
- `POST /v1/tasks` — durable queue submission (HTTP 202)
- `GET /v1/tasks/{task_id}` — retrieve task and status
- `GET /v1/tasks` — recent tasks (limit 1–100)
- `GET /v1/jobs/stats` — queue status counts
- `GET /v1/tools` — list allow-listed tools
- `POST /v1/tools/call` — execute a validated built-in tool
- `POST /v1/chat` — invoke configured chat provider

Protected endpoints require `X-API-Key` outside development, or whenever an API key is configured. Before exposing the service, set `APP_ENV=production` and a random `API_KEY` of at least 32 characters.

## Provider configuration

Set `LLM_PROVIDER=openai-compatible`, `OPENAI_COMPATIBLE_BASE_URL`, `OPENAI_COMPATIBLE_API_KEY`, and `OPENAI_COMPATIBLE_MODEL`. Remote provider URLs must use HTTPS; plain HTTP is permitted only for localhost development. Optionally set `LLM_FALLBACK_PROVIDER=local`. Never commit secrets.

## Tests

```bash
pytest
python -m compileall -q app tests
```

## Remaining milestones

Remote MCP server discovery and transport, tenant-scoped authorization, rate limits, structured observability, provider integration tests, real media/software production integrations, frontend, and deployment verification remain. Do not represent planned functionality as shipped until verified.

This repository is dedicated exclusively to DigiSone AI Studio.
