#!/usr/bin/env bash
set -euo pipefail

cd /app/api

echo "[migrate] generating prisma client"
npx prisma generate --schema /app/prisma/schema.prisma >/dev/null

echo "[migrate] applying prisma migrations"
npx prisma migrate deploy --schema /app/prisma/schema.prisma

if [[ "${LOAD_DEMO_SEED:-false}" == "true" ]]; then
  echo "[migrate] checking demo seed state"
  node /app/docker/ordering-system/seed-if-needed.mjs
else
  echo "[migrate] demo seed skipped"
fi
