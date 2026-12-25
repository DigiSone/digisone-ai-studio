# DigiSone AI Studio

DigiSone AI Studio is a modular multi-agent AI production platform.

## Implemented foundation

- FastAPI API service and health endpoint.
- Ten specialist prompt profiles with engine routing.
- Persistent SQLite-backed task queue with atomic worker claiming.
- Separate worker process; API submissions return HTTP 202 with a task ID and `queued` status.
- Task state and execution traces persist across API and worker processes.
- SQLite WAL mode, busy timeout, queue statistics, and bounded recent-task listing.
- Stale-job recovery: only jobs whose last update exceeds the configured recovery window are requeued; healthy running jobs are not reset.
- Explicit allow-listed text tools with strict Pydantic input validation; no arbitrary shell or Python execution.
- Local development provider and OpenAI-compatible provider with bounded HTTP timeout and sanitized failures.
- Environment validation, production API-key minimum length, and HTTPS enforcement for remote provider endpoints.
- Docker Compose API + worker services, tests, and GitHub Actions CI.

**Honest status:** Remote LLM-backed specialist prompts can generate structured text deliverables when a provider is configured. The local provider is a development stub, not an LLM. The ten engines are specialist prompt workflows, not complete media-production pipelines. There is no actual video rendering, audio synthesis, image generation, app deployment, 3D rendering, telephony, or autonomous campaign execution yet. MCP remote discovery/execution, tenant isolation, rate limiting, schema migrations, production operational hardening, and real media integrations remain unfinished. This is not production-ready.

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

## Docker Compose

```bash
cp .env.example .env
docker compose up --build -d
docker compose logs -f api worker
```

Both services share the persistent `studio-data` volume. Recovery requeues only jobs whose lease timestamp is older than the recovery window (default 300 seconds). The worker currently executes one job at a time per process. Execution is at-least-once: future integrations that perform external side effects must implement idempotency keys before retry/recovery is enabled for those effects.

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

Implement MCP-compatible remote tool discovery behind explicit server/tool allow-lists, tenant-scoped authorization, rate limits, schema migrations, structured observability, provider integration tests, and real media/software production integrations. Do not represent planned functionality as shipped until verified.

This repository is dedicated exclusively to DigiSone AI Studio.
