-- Unified pagination and hot-query contract for the parent platform.
--
-- Offset pagination request:
--   page:      1-based page number
--   page_size: capped by system_settings.pagination.max_page_size
--   sort_by:   whitelisted field on each endpoint
--   sort_dir:  ASC | DESC
--
-- Response shape recommendation:
-- {
--   "page": 1,
--   "pageSize": 20,
--   "total": 135,
--   "items": [...],
--   "hasMore": true
-- }
--
-- Cursor pagination recommendation for hot feeds:
--   cursor = last row's ordered tuple, usually (sort_field, id)
--   use keyset WHERE clauses to avoid deep OFFSET scans

-- Example 1: parent's pending approval list.
SELECT
  t.id,
  t.ticket_no,
  t.ticket_type,
  t.status,
  t.submitted_at,
  s.id AS student_id,
  s.real_name AS student_name
FROM approval_tickets t
JOIN students s ON s.id = t.student_id
WHERE t.parent_account_id = ?
  AND t.status = 'PENDING'
ORDER BY t.submitted_at DESC, t.id DESC
LIMIT ? OFFSET ?;

SELECT COUNT(*)
FROM approval_tickets t
WHERE t.parent_account_id = ?
  AND t.status = 'PENDING';

-- Example 2: parent view by child for approval center.
SELECT
  t.id,
  t.ticket_no,
  t.ticket_type,
  t.status,
  t.submitted_at
FROM approval_tickets t
WHERE t.parent_account_id = ?
  AND t.student_id = ?
ORDER BY t.submitted_at DESC, t.id DESC
LIMIT ? OFFSET ?;

-- Example 3: class feed list with offset pagination.
SELECT
  p.id,
  p.title,
  p.content,
  p.like_count,
  p.comment_count,
  p.is_pinned,
  p.published_at,
  a.display_name AS author_name
FROM feed_posts p
JOIN accounts a ON a.id = p.author_account_id
WHERE p.class_id = ?
  AND p.deleted_at IS NULL
  AND p.moderation_status = 'APPROVED'
ORDER BY p.is_pinned DESC, p.last_interacted_at DESC, p.id DESC
LIMIT ? OFFSET ?;

SELECT COUNT(*)
FROM feed_posts p
WHERE p.class_id = ?
  AND p.deleted_at IS NULL
  AND p.moderation_status = 'APPROVED';

-- Example 4: class feed keyset pagination for high-volume classes.
SELECT
  p.id,
  p.title,
  p.content,
  p.like_count,
  p.comment_count,
  p.is_pinned,
  p.last_interacted_at
FROM feed_posts p
WHERE p.class_id = ?
  AND p.deleted_at IS NULL
  AND p.moderation_status = 'APPROVED'
  AND (
    p.is_pinned < ?
    OR (p.is_pinned = ? AND p.last_interacted_at < ?)
    OR (p.is_pinned = ? AND p.last_interacted_at = ? AND p.id < ?)
  )
ORDER BY p.is_pinned DESC, p.last_interacted_at DESC, p.id DESC
LIMIT ?;

-- Example 5: class feed comments, newest first within one post.
SELECT
  c.id,
  c.parent_comment_id,
  c.root_comment_id,
  c.content,
  c.like_count,
  c.reply_count,
  c.created_at,
  a.display_name AS author_name
FROM feed_comments c
JOIN accounts a ON a.id = c.author_account_id
WHERE c.post_id = ?
  AND c.deleted_at IS NULL
  AND c.moderation_status = 'APPROVED'
ORDER BY c.created_at DESC, c.id DESC
LIMIT ? OFFSET ?;

SELECT COUNT(*)
FROM feed_comments c
WHERE c.post_id = ?
  AND c.deleted_at IS NULL
  AND c.moderation_status = 'APPROVED';

-- Example 6: child reward order history.
SELECT
  o.id,
  o.order_no,
  o.reward_title_snapshot,
  o.reward_type_snapshot,
  o.status,
  o.fulfillment_status,
  o.created_at
FROM reward_orders o
WHERE o.student_id = ?
ORDER BY o.created_at DESC, o.id DESC
LIMIT ? OFFSET ?;

SELECT COUNT(*)
FROM reward_orders o
WHERE o.student_id = ?;

-- Example 7: reward marketplace page, filtered by class + season.
SELECT
  r.id,
  r.code,
  r.reward_type,
  r.title,
  r.price_star,
  r.price_lottery_ticket,
  r.stock_total,
  r.stock_locked,
  r.stock_used,
  r.sort_order
FROM reward_items r
WHERE r.scope_class_id = ?
  AND r.season_id = ?
  AND r.status = 'ACTIVE'
ORDER BY r.sort_order ASC, r.id ASC
LIMIT ? OFFSET ?;

-- Example 8: knowledge plaza list.
SELECT
  k.id,
  k.title,
  k.summary,
  k.is_featured,
  k.published_at
FROM knowledge_contents k
WHERE k.category_id = ?
  AND k.status = 'PUBLISHED'
ORDER BY k.is_featured DESC, k.sort_order ASC, k.id DESC
LIMIT ? OFFSET ?;

SELECT COUNT(*)
FROM knowledge_contents k
WHERE k.category_id = ?
  AND k.status = 'PUBLISHED';

-- Example 9: child growth ledger history.
SELECT
  e.id,
  e.asset_type,
  e.delta_value,
  e.balance_before,
  e.balance_after,
  e.source_type,
  e.source_id,
  e.occurred_at
FROM growth_ledger_entries e
WHERE e.student_season_id = ?
ORDER BY e.occurred_at DESC, e.id DESC
LIMIT ? OFFSET ?;

SELECT COUNT(*)
FROM growth_ledger_entries e
WHERE e.student_season_id = ?;

-- Example 10: leaderboard top N for a ready snapshot.
SELECT
  e.rank_position,
  e.student_id,
  s.real_name,
  e.score_value,
  e.delta_rank
FROM leaderboard_snapshot_entries e
JOIN leaderboard_snapshots snap ON snap.id = e.snapshot_id
JOIN students s ON s.id = e.student_id
WHERE snap.class_id = ?
  AND snap.season_id = ?
  AND snap.board_type = ?
  AND snap.status = 'READY'
  AND snap.period_key = ?
ORDER BY snap.version DESC, e.rank_position ASC
LIMIT ?;

-- Example 11: latest ready snapshot lookup before reading leaderboard entries.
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

-- Example 12: notification center with child switch support.
SELECT
  n.id,
  n.type,
  n.title,
  n.content,
  n.biz_type,
  n.biz_id,
  n.status,
  n.created_at
FROM notification_messages n
WHERE n.recipient_account_id = ?
  AND (? IS NULL OR n.recipient_student_id = ?)
ORDER BY n.created_at DESC, n.id DESC
LIMIT ? OFFSET ?;

SELECT COUNT(*)
FROM notification_messages n
WHERE n.recipient_account_id = ?
  AND (? IS NULL OR n.recipient_student_id = ?);

-- Redis cache source query 1: parent pending approvals summary.
-- Key suggestion: parent:{parentAccountId}:pending-approvals
SELECT
  t.parent_account_id,
  t.student_id,
  COUNT(*) AS pending_count,
  MAX(t.submitted_at) AS latest_submitted_at
FROM approval_tickets t
WHERE t.parent_account_id = ?
  AND t.status = 'PENDING'
GROUP BY t.parent_account_id, t.student_id;

-- Redis cache source query 2: leaderboard snapshot payload.
-- Key suggestion: leaderboard:{seasonId}:{classId}:{boardType}:{periodKey}
SELECT
  snap.id AS snapshot_id,
  snap.version,
  snap.snapshot_at,
  snap.total_participants,
  e.rank_position,
  e.student_id,
  stu.real_name,
  e.score_value,
  e.star_balance,
  e.growth_value,
  e.lottery_ticket,
  e.rank_score,
  e.delta_rank
FROM leaderboard_snapshots snap
JOIN leaderboard_snapshot_entries e ON e.snapshot_id = snap.id
JOIN students stu ON stu.id = e.student_id
WHERE snap.id = ?
ORDER BY e.rank_position ASC;

-- Redis cache source query 3: student home dashboard aggregate.
-- Key suggestion: student-season:{studentSeasonId}:dashboard
SELECT
  ss.id AS student_season_id,
  ss.student_id,
  ss.season_id,
  ss.current_star_balance,
  ss.current_lottery_ticket_balance,
  ss.current_growth_value_balance,
  ss.current_rank_score,
  ss.task_assigned_count,
  ss.task_approved_count,
  ss.task_rejected_count,
  ss.pending_review_count,
  (
    SELECT COUNT(*)
    FROM notification_messages n
    WHERE n.recipient_account_id = ?
      AND n.recipient_student_id = ss.student_id
      AND n.status = 'UNREAD'
  ) AS unread_notification_count
FROM student_seasons ss
WHERE ss.id = ?;
