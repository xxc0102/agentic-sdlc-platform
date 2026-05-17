#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -f .runtime/runtime.env ]]; then
  # shellcheck disable=SC1091
  source .runtime/runtime.env
fi

curl -fsS http://127.0.0.1:8000/api/health >/dev/null

RUN_JSON="$(
  curl -fsS -X POST http://127.0.0.1:8000/api/runs \
    -H "Content-Type: application/json" \
    -d "{\"requirement\":\"Create a small todo API with tests\",\"project_path\":\"$ROOT_DIR/projects/todo-api\",\"base_ref\":\"HEAD\"}"
)"

RUN_ID="$(uv run python -c 'import json,sys; print(json.load(sys.stdin)["run_id"])' <<<"$RUN_JSON")"

curl -fsS -X POST "http://127.0.0.1:8000/api/runs/${RUN_ID}/approve-spec" \
  -H "Content-Type: application/json" \
  -d '{"feedback":"Spec approved. Continue implementation."}' >/dev/null

for _ in {1..120}; do
  STATUS_JSON="$(curl -fsS "http://127.0.0.1:8000/api/runs/${RUN_ID}")"
  STATUS="$(uv run python -c 'import json,sys; print(json.load(sys.stdin)["status"])' <<<"$STATUS_JSON")"
  if [[ "$STATUS" == "completed" ]]; then
    test -f "artifacts/${RUN_ID}/spec.md"
    test -f "artifacts/${RUN_ID}/plan.md"
    test -f "artifacts/${RUN_ID}/acceptance-report.md"
    echo "smoke test passed"
    echo "run_id=${RUN_ID}"
    exit 0
  fi
  if [[ "$STATUS" == "failed" || "$STATUS" == "cancelled" || "$STATUS" == "temporal_start_failed" ]]; then
    echo "smoke test failed with status ${STATUS}" >&2
    exit 1
  fi
  sleep 1
done

echo "smoke test timed out for run ${RUN_ID}" >&2
exit 1
