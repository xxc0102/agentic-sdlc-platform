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
TEMPORAL_RETENTION="${TEMPORAL_RETENTION:-336h}"
API_BASE_URL="http://127.0.0.1:8000"
API_HEALTH_URL="${API_BASE_URL}/api/health"
CONSOLE_URL="${API_BASE_URL}/console"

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

wait_for_postgres() {
  echo "Waiting for Postgres..."
  for _ in {1..60}; do
    if pg_isready -h 127.0.0.1 -p 55432 -U agentic_sdlc >/dev/null 2>&1; then
      echo "Postgres ready"
      return 0
    fi
    sleep 2
  done
  echo "Postgres did not become ready" >&2
  return 1
}

docker_compose() {
  if ! command -v docker >/dev/null 2>&1; then
    echo "docker is required for AGENTIC_STACK_MODE=docker" >&2
    return 1
  fi
  if docker info >/dev/null 2>&1; then
    docker compose "$@"
    return 0
  fi
  if command -v sudo >/dev/null 2>&1; then
    sudo docker compose "$@"
    return 0
  fi
  echo "docker daemon access failed and sudo is unavailable" >&2
  return 1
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

configure_temporal_namespace() {
  if [[ ! -x .runtime/bin/temporal ]]; then
    return 0
  fi
  .runtime/bin/temporal operator namespace update \
    --address "$TEMPORAL_ADDRESS" \
    --namespace default \
    --retention "$TEMPORAL_RETENTION" \
    >/dev/null
  echo "Temporal namespace retention: ${TEMPORAL_RETENTION}"
}

if [[ "$STACK_MODE" == "docker" ]]; then
  docker_compose up -d
  wait_for_postgres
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

configure_temporal_namespace

cat > .runtime/runtime.env <<EOF
export AGENTIC_STACK_MODE="$STACK_MODE"
export TEMPORAL_RETENTION="$TEMPORAL_RETENTION"
export API_BASE_URL="$API_BASE_URL"
export API_HEALTH_URL="$API_HEALTH_URL"
export CONSOLE_URL="$CONSOLE_URL"
export DATABASE_URL="$DATABASE_URL"
export TEMPORAL_ADDRESS="$TEMPORAL_ADDRESS"
export TEMPORAL_UI_URL="$TEMPORAL_UI_URL"
export START_TEMPORAL_WORKFLOWS=true
export CODEX_PROVIDER="${CODEX_PROVIDER:-}"
export CODEX_HOME="${CODEX_HOME:-}"
export CODEX_SUB2API_HOME="${CODEX_SUB2API_HOME:-}"
export CODEX_SERVER_DOC="${CODEX_SERVER_DOC:-/mnt/d/桌面/服务器.md}"
export CODEX_API_BASE_URL="${CODEX_API_BASE_URL:-}"
export CODEX_SERVICE_TIER="${CODEX_SERVICE_TIER:-fast}"
export CODEX_MODE="${CODEX_MODE:-exec}"
export CODEX_MODEL="${CODEX_MODEL:-gpt-5.4-fast}"
export CODEX_SANDBOX="${CODEX_SANDBOX:-workspace-write}"
export CODEX_DRY_RUN="${CODEX_DRY_RUN:-true}"
export CODEX_SESSION_MODE="${CODEX_SESSION_MODE:-fresh}"
export CODEX_EXEC_IDLE_TIMEOUT_SECONDS="${CODEX_EXEC_IDLE_TIMEOUT_SECONDS:-900}"
export DEPLOY_ENABLED="${DEPLOY_ENABLED:-false}"
export DEPLOY_REQUIRE_APPROVAL="${DEPLOY_REQUIRE_APPROVAL:-true}"
export DEPLOY_SERVER_DOC="${DEPLOY_SERVER_DOC:-/mnt/d/桌面/服务器.md}"
export DEPLOY_TARGET_HOST="${DEPLOY_TARGET_HOST:-185.197.30.147}"
export DEPLOY_TARGET_PORT="${DEPLOY_TARGET_PORT:-16525}"
export DEPLOY_TARGET_USER="${DEPLOY_TARGET_USER:-root}"
export DEPLOY_SSH_KEY="${DEPLOY_SSH_KEY:-}"
export DEPLOY_BASE_PATH="${DEPLOY_BASE_PATH:-/opt/agentic-deployments}"
export DEPLOY_PUBLIC_BASE_URL="${DEPLOY_PUBLIC_BASE_URL:-http://185.197.30.147}"
export DEPLOY_PUBLIC_PORT="${DEPLOY_PUBLIC_PORT:-10000}"
export DEPLOY_CONTAINER_PORT="${DEPLOY_CONTAINER_PORT:-8080}"
export DEPLOY_HEALTH_PATH="${DEPLOY_HEALTH_PATH:-/health}"
export DEPLOY_TIMEOUT_SECONDS="${DEPLOY_TIMEOUT_SECONDS:-900}"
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
for _ in {1..120}; do
  if curl -fsS "$API_HEALTH_URL" >/dev/null 2>&1; then
    echo "API ready"
    echo "Stack mode:   ${STACK_MODE}"
    echo "API health:   ${API_HEALTH_URL}"
    echo "Console:      ${CONSOLE_URL}"
    echo "Temporal UI:  ${TEMPORAL_UI_URL}"
    echo "Healthcheck:  bash scripts/check-stack.sh"
    exit 0
  fi
  sleep 1
done

echo "API did not become ready. See artifacts/dev-api.log" >&2
exit 1
