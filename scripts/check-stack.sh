#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -f .runtime/runtime.env ]]; then
  # shellcheck disable=SC1091
  source .runtime/runtime.env
fi

if [[ -f .runtime/chainlit.env ]]; then
  # shellcheck disable=SC1091
  source .runtime/chainlit.env
fi

API_BASE_URL="${API_BASE_URL:-${PLATFORM_API_BASE:-http://127.0.0.1:8000}}"
API_HEALTH_URL="${API_HEALTH_URL:-${API_BASE_URL}/api/health}"
CONSOLE_URL="${CONSOLE_URL:-${API_BASE_URL}/console}"
TEMPORAL_UI_URL="${TEMPORAL_UI_URL:-http://127.0.0.1:8233}"
CHAINLIT_URL="${CHAINLIT_URL:-http://127.0.0.1:${CHAINLIT_PORT:-8501}}"
CHAINLIT_AUTH_CONFIG_URL="${CHAINLIT_AUTH_CONFIG_URL:-${CHAINLIT_URL}/auth/config}"
REQUIRE_WORKER=false
REQUIRE_CHAINLIT=false

for arg in "$@"; do
  case "$arg" in
    --require-worker)
      REQUIRE_WORKER=true
      ;;
    --require-chainlit)
      REQUIRE_CHAINLIT=true
      ;;
    *)
      echo "Unknown argument: ${arg}" >&2
      exit 2
      ;;
  esac
done

check_url() {
  local url="$1"
  local label="$2"
  local hint="$3"

  echo "Checking ${label}: ${url}"
  if curl -fsS "$url" >/dev/null 2>&1; then
    echo "OK  ${label}"
    return 0
  fi

  echo "${label} is not ready. See ${hint}" >&2
  return 1
}

check_pid() {
  local pid_file="$1"
  local label="$2"
  local hint="$3"

  if [[ ! -f "$pid_file" ]]; then
    echo "${label} pid file is missing. See ${hint}" >&2
    return 1
  fi

  if ! kill -0 "$(cat "$pid_file")" >/dev/null 2>&1; then
    echo "${label} process is not running. See ${hint}" >&2
    return 1
  fi

  echo "OK  ${label}"
}

check_url "$API_HEALTH_URL" "API health" "artifacts/dev-api.log"
check_url "$TEMPORAL_UI_URL" "Temporal UI" "artifacts/dev-temporal.log"
check_url "$CONSOLE_URL" "Console" "artifacts/dev-api.log"

if [[ "${AGENTIC_STACK_MODE:-local}" == "docker" ]] && command -v pg_isready >/dev/null 2>&1; then
  echo "Checking Postgres: 127.0.0.1:55432"
  if pg_isready -h 127.0.0.1 -p 55432 -U agentic_sdlc >/dev/null 2>&1; then
    echo "OK  Postgres"
  else
    echo "Postgres is not ready. See docker compose ps and docker compose logs" >&2
    exit 1
  fi
fi

if [[ -f .runtime/worker.pid || "$REQUIRE_WORKER" == "true" ]]; then
  check_pid ".runtime/worker.pid" "Worker" "artifacts/dev-worker.log"
  if grep -q "Temporal worker started on task queue" artifacts/dev-worker.log 2>/dev/null; then
    echo "OK  Worker ready log"
  else
    echo "Worker readiness log line is missing. See artifacts/dev-worker.log" >&2
    exit 1
  fi
fi

if [[ -f .runtime/chainlit.pid || "$REQUIRE_CHAINLIT" == "true" ]]; then
  check_pid ".runtime/chainlit.pid" "Chainlit" ".runtime/chainlit.log"
  check_url "$CHAINLIT_AUTH_CONFIG_URL" "Chainlit auth config" ".runtime/chainlit.log"
fi

echo "Stack health checks passed"
