#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/.env.parent-platform}"
COMPOSE_FILE="$ROOT_DIR/docker-compose.parent-platform.yml"
MYSQL_BACKUP="${1:-}"
REDIS_BACKUP="${2:-}"

if [[ -z "$MYSQL_BACKUP" ]]; then
  echo "usage: bash scripts/parent-platform-restore.sh <mysql.sql.gz> [redis.rdb]" >&2
  exit 1
fi

set -a
source "$ENV_FILE"
set +a

cd "$ROOT_DIR"

gunzip -c "$MYSQL_BACKUP" | docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" exec -T mysql \
  mysql -u"${MYSQL_USER}" -p"${MYSQL_PASSWORD}" "${MYSQL_DATABASE}"

if [[ -n "$REDIS_BACKUP" ]]; then
  docker cp "$REDIS_BACKUP" sunny-parent-redis:/data/dump.rdb
  docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" restart redis
fi

echo "restore completed"
