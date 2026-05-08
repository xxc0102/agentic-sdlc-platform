# Agentic SDLC Platform

Workflow-driven software delivery platform built with Temporal, LangGraph, Codex CLI, FastAPI, Postgres, and Git worktrees.

## Local Start

```bash
uv sync --extra dev
bash scripts/dev-start.sh
bash scripts/run-worker.sh --background
bash scripts/smoke-test.sh
```

Open Temporal UI at http://127.0.0.1:8088 and API health at http://127.0.0.1:8000/api/health.

## Runtime Modes

The default local mode is safe and deterministic:

```dotenv
CODEX_DRY_RUN=true
```

Set it to `false` after credentials and sandbox rules are ready:

```dotenv
CODEX_DRY_RUN=false
CODEX_MODE=exec
CODEX_MODEL=gpt-5.4
CODEX_SANDBOX=workspace-write
```

## Ports

- API: `8000`
- Temporal: `7233`
- Temporal UI: `8088`
- Platform Postgres: host `55432` mapped to container `5432`

The nonstandard Postgres host port avoids colliding with an existing local Postgres on `5432`.

