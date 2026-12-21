# AgenticAI

A workflow and agent platform that runs on your own server. One `docker-compose`
file starts the application, a database and a local model runtime, so prompts,
workflow data and credentials stay on your infrastructure. The model layer can
point at an external provider if you choose to.

## What it is

- A node-based workflow engine (graph of steps, execution state, memory)
- A model layer with providers for a local runtime (Ollama) and hosted APIs
- FastAPI backend, Next.js frontend, PostgreSQL for storage
- Credentials encrypted at rest; provider keys supplied via environment

## Run it

```bash
cp .env.example .env      # fill in CREDENTIAL_ENCRYPTION_KEY
docker compose up --build
```

Services started:

| Service | Port | Role |
| --- | --- | --- |
| `backend` | 8000 | FastAPI app, workflow execution |
| `frontend` | 3000 | Next.js UI |
| `postgres` | 5432 | Storage |
| `ollama` | 11434 | Local model runtime |

Default model: `qwen3:8b` via `MODEL_PROVIDER=ollama`,
`MODEL_BASE_URL=http://ollama:11434`. Change `MODEL_PROVIDER` to use a hosted
provider instead; the compose file already passes `ANTHROPIC_API_KEY` and
`MODEL_API_KEY` through when set.

## Layout

- `backend/app` — API, workflow engine (`execution/`), models (`models/`), tools
- `backend/tests` — pytest suite (graph, registry, execution)
- `frontend/src` — Next.js app

## Status

Personal platform, in development. Not a shipped client deployment.

[TODO: one screenshot of a workflow run]
