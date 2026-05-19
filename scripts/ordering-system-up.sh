#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/deploy/ordering-system/.env}"
COMPOSE_FILE="$ROOT_DIR/docker-compose.ordering-system.yml"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "missing env file: $ENV_FILE" >&2
  echo "next step: cp $ROOT_DIR/deploy/ordering-system/.env.example $ENV_FILE" >&2
  exit 1
fi

cd "$ROOT_DIR"

docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" up -d mysql redis
bash "$ROOT_DIR/scripts/ordering-system-migrate.sh"
docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" up -d api admin-web nginx
bash "$ROOT_DIR/scripts/ordering-system-healthcheck.sh"

echo "ordering system is ready"
