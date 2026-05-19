-- Redis hot-cache source blueprint for the parent platform.
--
-- Suggested key families:
--   parent:{parentAccountId}:pending-approvals
--   parent:{parentAccountId}:notifications:{studentId|all}
--   student-season:{studentSeasonId}:dashboard
--   leaderboard:{seasonId}:{classId}:{boardType}:{periodKey}
--   reward-mall:{classId}:{seasonId}:{page}
--
-- Suggested TTLs:
--   pending approvals: 60s
--   notification list: 60s
--   leaderboard snapshot: 300s
--   student dashboard: 120s
--   reward mall list: 300s
--
-- Invalidation triggers:
--   approval_tickets status change
--   task_submissions create/review
--   growth_settlements applied/rollback
--   reward_orders status change
--   notification_messages insert/read
--   leaderboard_snapshots new READY version

-- 1. Parent pending approval summary.
SELECT
  t.parent_account_id,
  t.student_id,
  COUNT(*) AS pending_count,
  MAX(t.submitted_at) AS latest_submitted_at
FROM approval_tickets t
WHERE t.parent_account_id = ?
  AND t.status = 'PENDING'
GROUP BY t.parent_account_id, t.student_id;

-- 2. Parent notification badge counts by child.
SELECT
  n.recipient_account_id,
  COALESCE(n.recipient_student_id, 0) AS recipient_student_scope,
  COUNT(*) AS unread_count,
  MAX(n.created_at) AS latest_created_at
FROM notification_messages n
WHERE n.recipient_account_id = ?
  AND n.status = 'UNREAD'
GROUP BY n.recipient_account_id, COALESCE(n.recipient_student_id, 0);

-- 3. Student dashboard aggregate.
SELECT
  ss.id AS student_season_id,
  ss.student_id,
  ss.season_id,
  ss.class_id,
  ss.current_star_balance,
  ss.current_lottery_ticket_balance,
  ss.current_growth_value_balance,
  ss.current_rank_score,
  ss.task_assigned_count,
  ss.task_approved_count,
  ss.task_rejected_count,
  ss.pending_review_count,
  ss.last_settled_at
FROM student_seasons ss
WHERE ss.id = ?;

-- 4. Latest READY leaderboard snapshot lookup.
SELECT
  snap.id,
  snap.version,
  snap.snapshot_at,
  snap.total_participants
FROM leaderboard_snapshots snap
WHERE snap.season_id = ?
  AND snap.class_id = ?
  AND snap.board_type = ?
  AND snap.period_key = ?
  AND snap.status = 'READY'
ORDER BY snap.version DESC
LIMIT 1;

-- 5. Leaderboard payload for Redis serialization.
SELECT
  e.rank_position,
  e.student_id,
  stu.real_name,
  e.score_value,
  e.star_balance,
  e.growth_value,
  e.lottery_ticket,
  e.rank_score,
  e.delta_rank
FROM leaderboard_snapshot_entries e
JOIN students stu ON stu.id = e.student_id
WHERE e.snapshot_id = ?
ORDER BY e.rank_position ASC;

-- 6. Reward mall cards for one class-season scope.
SELECT
  r.id,
  r.code,
  r.reward_type,
  r.title,
  r.price_star,
  r.price_lottery_ticket,
  r.price_growth_value,
  r.stock_total,
  r.stock_locked,
  r.stock_used,
  r.per_child_limit,
  r.sort_order
FROM reward_items r
WHERE r.scope_class_id = ?
  AND r.season_id = ?
  AND r.status = 'ACTIVE'
ORDER BY r.sort_order ASC, r.id ASC
LIMIT ? OFFSET ?;

-- 7. Cache warm source for a parent's recent reward orders.
SELECT
  o.id,
  o.student_id,
  o.order_no,
  o.reward_title_snapshot,
  o.status,
  o.fulfillment_status,
  o.created_at,
  o.updated_at
FROM reward_orders o
WHERE o.parent_account_id = ?
ORDER BY o.created_at DESC, o.id DESC
LIMIT ?;
