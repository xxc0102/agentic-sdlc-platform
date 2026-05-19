#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/deploy/birthday-page/.env}"
COMPOSE_FILE="$ROOT_DIR/deploy/birthday-page/compose.yml"
SERVICE="${1:-birthday-page}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "missing env file: $ENV_FILE" >&2
  echo "next step: cp $ROOT_DIR/deploy/birthday-page/.env.example $ENV_FILE" >&2
  exit 1
fi

compose() {
  if docker compose version >/dev/null 2>&1; then
    docker compose "$@"
    return
  fi

  if command -v docker-compose >/dev/null 2>&1; then
    docker-compose "$@"
    return
  fi

  echo "docker compose is not available" >&2
  exit 1
}

cd "$ROOT_DIR"
compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" logs -f "$SERVICE"
