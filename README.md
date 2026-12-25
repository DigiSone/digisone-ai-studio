# DigiSone AI Studio

DigiSone AI Studio is a modular multi-agent AI production platform.

## Implemented foundation

- FastAPI API service and health endpoint.
- Ten-engine catalog; these are registered roadmap entries, not finished production engines.
- Task planner, traceable orchestrator-to-specialist routing, and SQLite task persistence.
- Explicit allow-listed tool registry with Pydantic argument validation; no arbitrary function or shell execution.
- Local development chat provider and OpenAI-compatible chat-completions adapter.
- Configurable provider fallback (`LLM_FALLBACK_PROVIDER`) with bounded sequential attempts and sanitized failure reporting.
- API-key gate, Docker configuration, automated tests, and GitHub Actions CI.

**Honest status:** task requests are currently planned and persisted, not completed by specialist production workflows. The local chat provider is a deterministic development stub. MCP network discovery/execution, specialist engine workflows, tenant isolation, rate limiting, migrations, and production hardening remain unfinished. This project is not production-ready.

## Planned engines

1. Video Studio  2. Audio Studio  3. Image Factory  4. App Forge  5. SEO Engine
6. Deck Architect  7. Market Intelligence  8. Growth Swarm  9. 3D Foundry  10. Voice Agents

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
- `POST /v1/tasks` — plan and persist a task
- `GET /v1/tasks/{task_id}` — retrieve a task
- `GET /v1/tasks` — recent tasks
- `GET /v1/tools` — list allow-listed tools
- `POST /v1/tools/call` — execute a validated built-in tool
- `POST /v1/chat` — invoke configured chat provider

Protected endpoints require `X-API-Key` when `APP_ENV` is not `development`, or whenever a key is configured. Before exposing the service, set `APP_ENV=production` and a strong `API_KEY`.

## Provider configuration

Set `LLM_PROVIDER=openai-compatible`, `OPENAI_COMPATIBLE_BASE_URL`, `OPENAI_COMPATIBLE_API_KEY`, and `OPENAI_COMPATIBLE_MODEL`. Optionally set `LLM_FALLBACK_PROVIDER=local` or another configured provider identifier. Fallback is sequential and limited to the configured primary and one fallback; no unbounded retry loop is used. Keep secrets in environment variables, never in Git.

## Tests

```bash
pytest
python -m compileall -q app tests
```

## Next milestones

Implement actual specialist execution, richer agent handoffs, MCP-compatible remote tool discovery behind explicit server/tool allow-lists, tenant-scoped authorization, rate limits, schema migrations, structured observability, and provider integration tests. Do not represent planned functionality as shipped until verified.

This repository is dedicated exclusively to DigiSone AI Studio.
