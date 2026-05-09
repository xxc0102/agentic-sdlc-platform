#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

mkdir -p .runtime artifacts
if [[ ! -f .env ]]; then
  cp .env.example .env
fi

uv sync --extra dev

STACK_MODE="${AGENTIC_STACK_MODE:-local}"

wait_for_port() {
  local host="$1"
  local port="$2"
  local label="$3"
  echo "Waiting for ${label}..."
  for _ in {1..90}; do
    if uv run python - <<PY >/dev/null 2>&1
import socket
with socket.create_connection(("${host}", ${port}), timeout=2):
    pass
PY
    then
      echo "${label} ready"
      return 0
    fi
    sleep 2
  done
  echo "${label} did not become ready" >&2
  return 1
}

port_open() {
  local host="$1"
  local port="$2"
  uv run python - <<PY >/dev/null 2>&1
import socket
with socket.create_connection(("${host}", ${port}), timeout=1):
    pass
PY
}

ensure_temporal_cli() {
  if [[ -x .runtime/bin/temporal ]]; then
    return 0
  fi
  local url="https://github.com/temporalio/cli/releases/download/v1.7.0/temporal_cli_1.7.0_linux_amd64.tar.gz"
  local out=".runtime/downloads/temporal_cli_1.7.0_linux_amd64.tar.gz"
  mkdir -p .runtime/downloads .runtime/bin
  for i in $(seq 1 60); do
    echo "Downloading Temporal CLI attempt ${i}"
    if curl -fL -C - --connect-timeout 20 --retry 2 --retry-delay 2 "$url" -o "$out"; then
      break
    fi
    sleep 2
  done
  tar -tzf "$out" >/dev/null
  tar -xzf "$out" -C .runtime/bin
}

if [[ "$STACK_MODE" == "docker" ]]; then
  sudo docker compose up -d
  echo "Waiting for Postgres..."
  for _ in {1..60}; do
    if pg_isready -h 127.0.0.1 -p 55432 -U agentic_sdlc >/dev/null 2>&1; then
      echo "Postgres ready"
      break
    fi
    sleep 2
  done
  wait_for_port 127.0.0.1 7233 Temporal
  export DATABASE_URL="postgresql+psycopg://agentic_sdlc:agentic_sdlc@127.0.0.1:55432/agentic_sdlc"
  export TEMPORAL_ADDRESS="127.0.0.1:7233"
  export TEMPORAL_UI_URL="http://127.0.0.1:8088"
else
  ensure_temporal_cli
  export DATABASE_URL="sqlite+pysqlite:///$ROOT_DIR/.runtime/agentic_sdlc.db"
  export TEMPORAL_ADDRESS="127.0.0.1:7233"
  export TEMPORAL_UI_URL="http://127.0.0.1:8233"
  if port_open 127.0.0.1 7233; then
    echo "Temporal ready"
  else
    setsid .runtime/bin/temporal server start-dev \
      --ip 127.0.0.1 \
      --port 7233 \
      --ui-port 8233 \
      --db-filename "$ROOT_DIR/.runtime/temporal.db" \
      > artifacts/dev-temporal.log 2>&1 < /dev/null &
    echo $! > .runtime/temporal.pid
    wait_for_port 127.0.0.1 7233 Temporal
  fi
fi

cat > .runtime/runtime.env <<EOF
export DATABASE_URL="$DATABASE_URL"
export TEMPORAL_ADDRESS="$TEMPORAL_ADDRESS"
export TEMPORAL_UI_URL="$TEMPORAL_UI_URL"
export START_TEMPORAL_WORKFLOWS=true
export CODEX_MODE="${CODEX_MODE:-exec}"
export CODEX_MODEL="${CODEX_MODEL:-gpt-5.4}"
export CODEX_SANDBOX="${CODEX_SANDBOX:-workspace-write}"
export CODEX_DRY_RUN="${CODEX_DRY_RUN:-true}"
EOF

if [[ -f .runtime/api.pid ]] && kill -0 "$(cat .runtime/api.pid)" >/dev/null 2>&1; then
  echo "API already running"
else
  # shellcheck disable=SC1091
  source .runtime/runtime.env
  setsid uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 \
    > artifacts/dev-api.log 2>&1 < /dev/null &
  echo $! > .runtime/api.pid
fi

echo "Waiting for API..."
for _ in {1..60}; do
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
    echo "API ready"
    exit 0
  fi
  sleep 1
done

echo "API did not become ready. See artifacts/dev-api.log" >&2
exit 1
