#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -f .runtime/runtime.env ]]; then
  # shellcheck disable=SC1091
  source .runtime/runtime.env
fi

export PLATFORM_API_BASE="${PLATFORM_API_BASE:-${API_BASE_URL:-http://127.0.0.1:8000}}"
export CHAINLIT_PROJECT_PATH="${CHAINLIT_PROJECT_PATH:-/mnt/d/桌面/养虾一梯队/agentic-sdlc-platform}"
export CHAINLIT_AUTH_SECRET="${CHAINLIT_AUTH_SECRET:-agentic-sdlc-local-history-secret}"
export CHAINLIT_LOCAL_USERNAME="${CHAINLIT_LOCAL_USERNAME:-admin}"
export CHAINLIT_LOCAL_PASSWORD="${CHAINLIT_LOCAL_PASSWORD:-agentic-local}"
export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"

# Chainlit treats DATABASE_URL as its own persistence database and expects a
# native asyncpg DSN/schema. The platform .env uses DATABASE_URL for SQLAlchemy.
# Export empty values so Chainlit's dotenv loading cannot re-enable its data layer.
export DATABASE_URL=""
export LITERAL_API_KEY=""

mkdir -p .runtime

cat > .runtime/chainlit.env <<EOF
export CHAINLIT_URL="http://127.0.0.1:${CHAINLIT_PORT:-8501}"
export CHAINLIT_AUTH_CONFIG_URL="http://127.0.0.1:${CHAINLIT_PORT:-8501}/auth/config"
export CHAINLIT_LOCAL_USERNAME="${CHAINLIT_LOCAL_USERNAME}"
EOF

# shellcheck disable=SC1091
source .runtime/chainlit.env

command=(
  uv run --with chainlit --with asyncpg --with aiosqlite chainlit run app/chainlit_app.py
  --headless
  --host 127.0.0.1
  --port "${CHAINLIT_PORT:-8501}"
)

wait_for_chainlit() {
  for _ in {1..90}; do
    if curl -fsS "http://127.0.0.1:${CHAINLIT_PORT:-8501}/auth/config" >/dev/null 2>&1; then
      sleep 1
      if kill -0 "$(cat .runtime/chainlit.pid)" >/dev/null 2>&1; then
        return 0
      fi
      break
    fi
    if [[ -f .runtime/chainlit.pid ]] && ! kill -0 "$(cat .runtime/chainlit.pid)" >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
  echo "Chainlit did not become ready. See .runtime/chainlit.log" >&2
  if [[ -f .runtime/chainlit.log ]]; then
    tail -n 80 .runtime/chainlit.log >&2
  fi
  return 1
}

if [[ "${1:-}" == "--background" ]]; then
  setsid "${command[@]}" > .runtime/chainlit.log 2>&1 < /dev/null &
  echo "$!" > .runtime/chainlit.pid
  wait_for_chainlit
  echo "Chainlit started at ${CHAINLIT_URL}"
else
  "${command[@]}"
fi
