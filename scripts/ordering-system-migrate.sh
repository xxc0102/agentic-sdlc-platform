#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/deploy/ordering-system/.env}"
COMPOSE_FILE="$ROOT_DIR/docker-compose.ordering-system.yml"
LOAD_DEMO_SEED="${LOAD_DEMO_SEED:-}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "missing env file: $ENV_FILE" >&2
  echo "next step: cp $ROOT_DIR/deploy/ordering-system/.env.example $ENV_FILE" >&2
  exit 1
fi

if [[ -z "$LOAD_DEMO_SEED" ]]; then
  set -a
  source "$ENV_FILE"
  set +a
  LOAD_DEMO_SEED="${LOAD_DEMO_SEED:-true}"
fi

cd "$ROOT_DIR"
docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" run --rm \
  -e LOAD_DEMO_SEED="$LOAD_DEMO_SEED" \
  migrate
