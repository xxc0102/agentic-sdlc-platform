-- Integrity audit queries for high-risk boundaries.

-- 1. Family tasks must target exactly one child.
SELECT id, source, scope, student_id, class_id
FROM task_assignments
WHERE source = 'FAMILY'
  AND NOT (scope = 'STUDENT' AND student_id IS NOT NULL AND class_id IS NULL);

-- 2. Approval tickets must bind exactly one business target.
SELECT id, ticket_type, task_submission_id, reward_order_id
FROM approval_tickets
WHERE ((task_submission_id IS NOT NULL) + (reward_order_id IS NOT NULL)) <> 1;

-- 3. Approved / rejected submissions must carry review timestamps.
SELECT id, status, reviewed_at
FROM task_submissions
WHERE (status = 'PENDING_REVIEW' AND reviewed_at IS NOT NULL)
   OR (status IN ('APPROVED', 'REJECTED', 'REVOKED') AND reviewed_at IS NULL);

-- 4. One settlement rollback chain cannot fork.
SELECT rollback_of_settlement_id, COUNT(*) AS rollback_count
FROM growth_settlements
WHERE rollback_of_settlement_id IS NOT NULL
GROUP BY rollback_of_settlement_id
HAVING COUNT(*) > 1;

-- 5. Settlement totals should match ledger sums.
SELECT
  s.id,
  s.total_star_delta,
  COALESCE(SUM(CASE WHEN e.asset_type = 'STAR' THEN e.delta_value END), 0) AS ledger_star_delta,
  s.total_lottery_ticket_delta,
  COALESCE(SUM(CASE WHEN e.asset_type = 'LOTTERY_TICKET' THEN e.delta_value END), 0) AS ledger_ticket_delta,
  s.total_growth_value_delta,
  COALESCE(SUM(CASE WHEN e.asset_type = 'GROWTH_VALUE' THEN e.delta_value END), 0) AS ledger_growth_delta,
  s.total_rank_score_delta,
  COALESCE(SUM(CASE WHEN e.asset_type = 'RANK_SCORE' THEN e.delta_value END), 0) AS ledger_rank_delta
FROM growth_settlements s
LEFT JOIN growth_ledger_entries e ON e.settlement_id = s.id
GROUP BY
  s.id,
  s.total_star_delta,
  s.total_lottery_ticket_delta,
  s.total_growth_value_delta,
  s.total_rank_score_delta
HAVING
  s.total_star_delta <> ledger_star_delta
  OR s.total_lottery_ticket_delta <> ledger_ticket_delta
  OR s.total_growth_value_delta <> ledger_growth_delta
  OR s.total_rank_score_delta <> ledger_rank_delta;

-- 6. Reward order payload must match reward type.
SELECT id, reward_type_snapshot, shipping_address_json, promise_note
FROM reward_orders
WHERE (reward_type_snapshot = 'PHYSICAL' AND shipping_address_json IS NULL)
   OR (reward_type_snapshot = 'FAMILY_PROMISE' AND promise_note IS NULL);

-- 7. Duplicate likes should never exist, even before unique constraints are added to a legacy database.
SELECT post_id, account_id, COUNT(*) AS duplicate_count
FROM post_likes
GROUP BY post_id, account_id
HAVING COUNT(*) > 1;

SELECT comment_id, account_id, COUNT(*) AS duplicate_count
FROM comment_likes
GROUP BY comment_id, account_id
HAVING COUNT(*) > 1;

-- 8. Rank positions must be unique within each snapshot.
SELECT snapshot_id, rank_position, COUNT(*) AS duplicate_count
FROM leaderboard_snapshot_entries
GROUP BY snapshot_id, rank_position
HAVING COUNT(*) > 1;

-- 9. A parent should have at most one active default child binding.
SELECT parent_account_id, COUNT(*) AS active_default_count
FROM parent_child_bindings
WHERE status = 'ACTIVE' AND is_default = 1
GROUP BY parent_account_id
HAVING COUNT(*) > 1;

-- 10. A student should not have multiple active class memberships at the same time.
SELECT student_id, COUNT(*) AS active_membership_count
FROM class_students
WHERE status = 'ACTIVE' AND left_at IS NULL
GROUP BY student_id
HAVING COUNT(*) > 1;

-- 11. Student season counters must stay consistent with assignments and review states.
SELECT
  ss.id AS student_season_id,
  ss.task_assigned_count,
  ss.task_approved_count,
  ss.task_rejected_count,
  ss.pending_review_count
FROM student_seasons ss
WHERE ss.task_approved_count + ss.task_rejected_count + ss.pending_review_count > ss.task_assigned_count;

-- 12. Class tasks should allow one first-attempt submission per student, not one per assignment globally.
SELECT task_assignment_id, student_id, attempt_no, COUNT(*) AS duplicate_count
FROM task_submissions
GROUP BY task_assignment_id, student_id, attempt_no
HAVING COUNT(*) > 1;

-- 13. Reward order timestamps must match the current order status.
SELECT id, status, approved_at, rejected_at, fulfilled_at, completed_at
FROM reward_orders
WHERE (status = 'PENDING' AND (approved_at IS NOT NULL OR rejected_at IS NOT NULL OR completed_at IS NOT NULL))
   OR (status IN ('APPROVED', 'FULFILLING') AND approved_at IS NULL)
   OR (status = 'SHIPPED' AND (approved_at IS NULL OR fulfilled_at IS NULL))
   OR (status = 'COMPLETED' AND (approved_at IS NULL OR fulfilled_at IS NULL OR completed_at IS NULL))
   OR (status = 'REJECTED' AND rejected_at IS NULL);

-- 14. Notification read state must match its status.
SELECT id, status, read_at
FROM notification_messages
WHERE (status = 'UNREAD' AND read_at IS NOT NULL)
   OR (status IN ('READ', 'ARCHIVED') AND read_at IS NULL);

-- 15. Outbox terminal states must have processed timestamps, and pending states must not.
SELECT id, status, available_at, processed_at, retry_count
FROM domain_event_outbox
WHERE (status IN ('PENDING', 'PROCESSING') AND processed_at IS NOT NULL)
   OR (status IN ('SUCCEEDED', 'FAILED', 'DEAD') AND processed_at IS NULL);

-- 16. Leaderboard snapshot participants should match entry counts.
SELECT
  s.id AS snapshot_id,
  s.total_participants,
  COUNT(e.id) AS actual_entry_count
FROM leaderboard_snapshots s
LEFT JOIN leaderboard_snapshot_entries e ON e.snapshot_id = s.id
GROUP BY s.id, s.total_participants
HAVING s.total_participants <> actual_entry_count;
