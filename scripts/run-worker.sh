#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
mkdir -p .runtime artifacts

if [[ -f .runtime/runtime.env ]]; then
  # shellcheck disable=SC1091
  source .runtime/runtime.env
fi

if [[ "${1:-}" == "--background" ]]; then
  if [[ -f .runtime/worker.pid ]] && kill -0 "$(cat .runtime/worker.pid)" >/dev/null 2>&1; then
    echo "Temporal worker already running on task queue sdlc-task-queue"
    exit 0
  fi
  setsid uv run python -m app.workflows.worker > artifacts/dev-worker.log 2>&1 < /dev/null &
  echo $! > .runtime/worker.pid
  for _ in {1..180}; do
    if grep -q "Temporal worker started on task queue" artifacts/dev-worker.log 2>/dev/null; then
      cat artifacts/dev-worker.log
      exit 0
    fi
    sleep 1
  done
  echo "Worker did not become ready. See artifacts/dev-worker.log" >&2
  exit 1
fi

uv run python -m app.workflows.worker
