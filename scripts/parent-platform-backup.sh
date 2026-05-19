#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/.env.parent-platform}"
BACKUP_DIR="${BACKUP_DIR:-$ROOT_DIR/deploy/parent-platform/backups}"
COMPOSE_FILE="$ROOT_DIR/docker-compose.parent-platform.yml"

mkdir -p "$BACKUP_DIR"

set -a
source "$ENV_FILE"
set +a

STAMP="$(date '+%Y%m%d-%H%M%S')"
MYSQL_FILE="$BACKUP_DIR/mysql-${STAMP}.sql.gz"
REDIS_FILE="$BACKUP_DIR/redis-${STAMP}.rdb"

cd "$ROOT_DIR"

docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" exec -T mysql \
  mysqldump \
  --single-transaction \
  --quick \
  --routines \
  --events \
  -u"${MYSQL_USER}" \
  -p"${MYSQL_PASSWORD}" \
  "${MYSQL_DATABASE}" | gzip > "$MYSQL_FILE"

docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" exec -T redis \
  redis-cli -a "${REDIS_PASSWORD}" --rdb /data/dump.rdb >/dev/null

docker cp sunny-parent-redis:/data/dump.rdb "$REDIS_FILE"

echo "mysql backup: $MYSQL_FILE"
echo "redis backup: $REDIS_FILE"
