# Architecture

Temporal owns durable execution. FastAPI accepts and controls runs. Postgres records run state, steps, gates, Codex calls, and artifacts. LangGraph supplies routing rules. Codex CLI executes implementation inside isolated Git worktrees.

Local smoke mode defaults to `CODEX_DRY_RUN=true` so the control plane can be verified without spending model calls.

