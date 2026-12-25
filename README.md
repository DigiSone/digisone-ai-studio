# DigiSone AI Studio

DigiSone AI Studio is a modular multi-agent AI production platform.

## Current implementation status

This repository now includes an initial API foundation: FastAPI service, deterministic local chat provider, optional OpenAI-compatible provider adapter, task planner, SQLite task persistence, ten-engine catalog, API-key gate, tests, Docker setup, and GitHub Actions CI.

**Honest status:** the ten specialist engines are catalogued, not implemented. Task requests are validated, planned, and persisted; production workflows are not executed yet. The local provider is a development stub, not an LLM. This is not production-ready.

## Planned engines
1. Video Studio
2. Audio Studio
3. Image Factory
4. App Forge
5. SEO Engine
6. Deck Architect
7. Market Intelligence
8. Growth Swarm
9. 3D Foundry
10. Voice Agents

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
- `GET /v1/engines` — specialist engine catalog
- `POST /v1/tasks` — plan and persist a task
- `GET /v1/tasks/{task_id}` — retrieve a task
- `GET /v1/tasks` — list recent tasks
- `POST /v1/chat` — call selected provider

Set `APP_ENV=production` and a strong `API_KEY` before exposing protected endpoints. Send it as `X-API-Key`. Configure a remote chat provider with `LLM_PROVIDER=openai-compatible`, `OPENAI_COMPATIBLE_BASE_URL`, `OPENAI_COMPATIBLE_API_KEY`, and `OPENAI_COMPATIBLE_MODEL`. Keep secrets in environment variables, never in Git.

## Tests

```bash
pytest
python -m compileall -q app tests
```

## Next engineering milestones
Implement specialist agent execution and handoffs; validated tool/MCP registry; tenant-aware authorization; rate limiting; migrations; observability; bounded retries/circuit breakers; provider integration tests; and deployment hardening. Do not treat planned capabilities as shipped until verified.

This repository is dedicated exclusively to DigiSone AI Studio.
