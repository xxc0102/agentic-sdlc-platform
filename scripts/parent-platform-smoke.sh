#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASE_URL="${PARENT_PLATFORM_BASE_URL:-http://127.0.0.1:3000}"
ADMIN_USER="${PARENT_PLATFORM_ADMIN_USER:-admin.ops}"
ADMIN_PASSWORD="${PARENT_PLATFORM_ADMIN_PASSWORD:-123456}"
WECHAT_CODE="${PARENT_PLATFORM_WECHAT_CODE:-mock:parent_chen}"

tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT

json_get() {
  local file="$1"
  local path="$2"
  node -e '
    const fs = require("fs");
    const data = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
    const keys = process.argv[2].split(".");
    let cur = data;
    for (const key of keys) {
      if (!key) continue;
      cur = cur?.[key];
    }
    if (typeof cur === "object") {
      process.stdout.write(JSON.stringify(cur));
    } else {
      process.stdout.write(String(cur ?? ""));
    }
  ' "$file" "$path"
}

curl_json() {
  local outfile="$1"
  shift
  curl -fsS "$@" >"$outfile"
}

echo "[smoke] health"
curl -fsS "${BASE_URL}/health" >/dev/null

echo "[smoke] parent login"
curl_json "$tmp_dir/parent-login.json" \
  -X POST "${BASE_URL}/auth/login/wechat" \
  -H "Content-Type: application/json" \
  -d "{\"code\":\"${WECHAT_CODE}\",\"nickName\":\"陈女士\"}"

PARENT_TOKEN="$(json_get "$tmp_dir/parent-login.json" "accessToken")"
ACTIVE_CHILD_ID="$(json_get "$tmp_dir/parent-login.json" "account.activeChildId")"
if [[ -z "$ACTIVE_CHILD_ID" ]]; then
  ACTIVE_CHILD_ID="$(json_get "$tmp_dir/parent-login.json" "children.0.studentId")"
fi
SEASON_ID="$(json_get "$tmp_dir/parent-login.json" "children.0.seasonId")"

echo "[smoke] parent home/tasks/approvals/feed/leaderboard/knowledge/rewards/notifications"
curl_json "$tmp_dir/home.json" -H "Authorization: Bearer ${PARENT_TOKEN}" "${BASE_URL}/parent/home?studentId=${ACTIVE_CHILD_ID}"
CLASS_ID="$(json_get "$tmp_dir/home.json" "activeChild.classId")"
SEASON_ID="${SEASON_ID:-$(json_get "$tmp_dir/home.json" "activeChild.seasonId")}"
curl -fsS -H "Authorization: Bearer ${PARENT_TOKEN}" "${BASE_URL}/tasks?studentId=${ACTIVE_CHILD_ID}&seasonId=${SEASON_ID}&page=1&pageSize=5" >/dev/null
curl -fsS -H "Authorization: Bearer ${PARENT_TOKEN}" "${BASE_URL}/approvals?studentId=${ACTIVE_CHILD_ID}&page=1&pageSize=5" >/dev/null
curl -fsS -H "Authorization: Bearer ${PARENT_TOKEN}" "${BASE_URL}/feed/posts?classId=${CLASS_ID}&seasonId=${SEASON_ID}&page=1&pageSize=5" >/dev/null
curl -fsS -H "Authorization: Bearer ${PARENT_TOKEN}" "${BASE_URL}/leaderboards/latest?classId=${CLASS_ID}&seasonId=${SEASON_ID}&boardType=CLASS_SEASON_STAR&periodKey=2026-05-18&limit=5" >/dev/null
curl -fsS -H "Authorization: Bearer ${PARENT_TOKEN}" "${BASE_URL}/knowledge/categories" >/dev/null
curl -fsS -H "Authorization: Bearer ${PARENT_TOKEN}" "${BASE_URL}/knowledge/contents?page=1&pageSize=5" >/dev/null
curl -fsS -H "Authorization: Bearer ${PARENT_TOKEN}" "${BASE_URL}/rewards/items?classId=${CLASS_ID}&seasonId=${SEASON_ID}&page=1&pageSize=5" >/dev/null
curl -fsS -H "Authorization: Bearer ${PARENT_TOKEN}" "${BASE_URL}/rewards/orders?studentId=${ACTIVE_CHILD_ID}&page=1&pageSize=5" >/dev/null
curl -fsS -H "Authorization: Bearer ${PARENT_TOKEN}" "${BASE_URL}/notifications?studentId=${ACTIVE_CHILD_ID}&page=1&pageSize=5" >/dev/null

echo "[smoke] upload policy/signature compat"
curl_json "$tmp_dir/upload.json" \
  -X POST "${BASE_URL}/uploads/policy" \
  -H "Authorization: Bearer ${PARENT_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"fileName":"proof-demo.jpg","mimeType":"image/jpeg","contentLength":2048,"bizType":"TASK_SUBMISSION"}'
UPLOAD_ASSET_ID="$(json_get "$tmp_dir/upload.json" "assetId")"
if [[ -z "$UPLOAD_ASSET_ID" ]]; then
  echo "missing assetId from upload policy" >&2
  exit 1
fi

echo "[smoke] admin login + parent ops domains"
curl_json "$tmp_dir/admin-login.json" \
  -X POST "${BASE_URL}/api/auth/login" \
  -H "Content-Type: application/json" \
  -d "{\"userName\":\"${ADMIN_USER}\",\"password\":\"${ADMIN_PASSWORD}\"}"
ADMIN_TOKEN="$(json_get "$tmp_dir/admin-login.json" "data.token")"

curl -fsS -H "Authorization: ${ADMIN_TOKEN}" "${BASE_URL}/api/user/info" >/dev/null
curl -fsS -H "Authorization: ${ADMIN_TOKEN}" "${BASE_URL}/api/v3/system/menus" >/dev/null

for domain in bindings school-roster seasons-tasks review-settlement class-social rankings knowledge mall-redemptions notifications runtime-status; do
  curl -fsS -H "Authorization: ${ADMIN_TOKEN}" "${BASE_URL}/api/admin/${domain}?current=1&size=2" >/dev/null
  curl -fsS -H "Authorization: ${ADMIN_TOKEN}" "${BASE_URL}/api/admin/${domain}/overview?current=1&size=2" >/dev/null
done

echo "parent platform smoke passed"
echo "base_url=${BASE_URL}"
echo "class_id=${CLASS_ID}"
echo "season_id=${SEASON_ID}"
