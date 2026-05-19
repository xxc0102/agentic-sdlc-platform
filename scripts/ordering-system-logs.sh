#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/deploy/ordering-system/.env}"
COMPOSE_FILE="$ROOT_DIR/docker-compose.ordering-system.yml"
SERVICE="${1:-}"

cd "$ROOT_DIR"
if [[ -n "$SERVICE" ]]; then
  shift
  docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" logs -f "$SERVICE" "$@"
else
  docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" logs -f "$@"
fi
