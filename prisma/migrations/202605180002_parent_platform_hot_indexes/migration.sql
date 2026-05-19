ALTER TABLE `student_seasons`
  DROP INDEX `idx_student_seasons_season_star_balance`,
  ADD CONSTRAINT `ck_student_seasons_task_counters` CHECK (
    `task_approved_count` + `task_rejected_count` + `pending_review_count` <= `task_assigned_count`
  ),
  ADD INDEX `idx_student_seasons_season_class_star_balance` (`season_id`, `class_id`, `current_star_balance`, `id`),
  ADD INDEX `idx_student_seasons_student_updated_at` (`student_id`, `updated_at`);

ALTER TABLE `task_submissions`
  DROP INDEX `uk_task_submissions_assignment_attempt_no`,
  ADD UNIQUE KEY `uk_task_submissions_assignment_student_attempt_no` (`task_assignment_id`, `student_id`, `attempt_no`),
  ADD INDEX `idx_task_submissions_season_status_submitted_at` (`season_id`, `status`, `submitted_at`, `id`);

ALTER TABLE `approval_tickets`
  ADD INDEX `idx_approval_tickets_student_status_submitted_at` (`student_id`, `status`, `submitted_at`, `id`);

ALTER TABLE `growth_settlements`
  ADD INDEX `idx_growth_settlements_student_season_id_applied_at` (`student_season_id`, `applied_at`, `id`);

ALTER TABLE `growth_ledger_entries`
  ADD INDEX `idx_growth_ledger_entries_source_asset_occurred` (`source_type`, `source_id`, `asset_type`, `occurred_at`);

ALTER TABLE `leaderboard_snapshots`
  ADD INDEX `idx_leaderboard_snapshots_scope_status_version` (`season_id`, `class_id`, `board_type`, `period_key`, `status`, `version`);

ALTER TABLE `feed_posts`
  ADD INDEX `idx_feed_posts_class_live_order` (`class_id`, `deleted_at`, `moderation_status`, `is_pinned`, `last_interacted_at`, `id`);

ALTER TABLE `feed_comments`
  ADD INDEX `idx_feed_comments_post_live_created` (`post_id`, `deleted_at`, `moderation_status`, `created_at`, `id`);

ALTER TABLE `reward_items`
  ADD INDEX `idx_reward_items_class_season_status_sort_order` (`scope_class_id`, `season_id`, `status`, `sort_order`, `id`);

ALTER TABLE `reward_orders`
  ADD CONSTRAINT `ck_reward_orders_status_timestamps` CHECK (
    (`status` = 'PENDING' AND `approved_at` IS NULL AND `rejected_at` IS NULL AND `completed_at` IS NULL)
    OR (`status` IN ('APPROVED', 'FULFILLING') AND `approved_at` IS NOT NULL AND `rejected_at` IS NULL)
    OR (`status` = 'SHIPPED' AND `approved_at` IS NOT NULL AND `fulfilled_at` IS NOT NULL)
    OR (`status` = 'COMPLETED' AND `approved_at` IS NOT NULL AND `fulfilled_at` IS NOT NULL AND `completed_at` IS NOT NULL)
    OR (`status` = 'REJECTED' AND `rejected_at` IS NOT NULL)
    OR (`status` = 'CANCELLED')
  ),
  ADD INDEX `idx_reward_orders_season_status_created_at` (`season_id`, `status`, `created_at`, `id`);

ALTER TABLE `notification_messages`
  ADD CONSTRAINT `ck_notification_messages_read_state` CHECK (
    (`status` = 'UNREAD' AND `read_at` IS NULL)
    OR (`status` IN ('READ', 'ARCHIVED') AND `read_at` IS NOT NULL)
  ),
  ADD INDEX `idx_notification_messages_account_student_status_created` (`recipient_account_id`, `recipient_student_id`, `status`, `created_at`, `id`),
  ADD INDEX `idx_notification_messages_biz` (`biz_type`, `biz_id`);

ALTER TABLE `domain_event_outbox`
  ADD CONSTRAINT `ck_domain_event_outbox_processed_state` CHECK (
    (`status` IN ('PENDING', 'PROCESSING') AND `processed_at` IS NULL)
    OR (`status` IN ('SUCCEEDED', 'FAILED', 'DEAD') AND `processed_at` IS NOT NULL)
  ),
  ADD INDEX `idx_domain_event_outbox_event_status_available` (`event_type`, `status`, `available_at`, `id`);
