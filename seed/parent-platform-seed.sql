SET NAMES utf8mb4;

INSERT INTO `media_assets`
(`id`, `object_key`, `bucket`, `file_name`, `mime_type`, `file_size`, `checksum_sha256`, `purpose`, `width`, `height`, `created_at`, `updated_at`)
VALUES
  (1001, 'avatars/parent-001.png', 'sunny-parent', 'parent-001.png', 'image/png', 12034, REPEAT('a', 64), 'AVATAR', 256, 256, '2026-05-18 08:00:00.000', '2026-05-18 08:00:00.000'),
  (1002, 'avatars/student-001.png', 'sunny-parent', 'student-001.png', 'image/png', 11000, REPEAT('b', 64), 'AVATAR', 256, 256, '2026-05-18 08:00:00.000', '2026-05-18 08:00:00.000'),
  (1003, 'avatars/student-002.png', 'sunny-parent', 'student-002.png', 'image/png', 11012, REPEAT('c', 64), 'AVATAR', 256, 256, '2026-05-18 08:00:00.000', '2026-05-18 08:00:00.000'),
  (1004, 'reward/badge-vip.png', 'sunny-parent', 'badge-vip.png', 'image/png', 9880, REPEAT('d', 64), 'REWARD', 400, 400, '2026-05-18 08:00:00.000', '2026-05-18 08:00:00.000'),
  (1005, 'reward/study-lamp.png', 'sunny-parent', 'study-lamp.png', 'image/png', 13210, REPEAT('e', 64), 'REWARD', 800, 800, '2026-05-18 08:00:00.000', '2026-05-18 08:00:00.000'),
  (1006, 'knowledge/family-reading.png', 'sunny-parent', 'family-reading.png', 'image/png', 12888, REPEAT('f', 64), 'KNOWLEDGE', 960, 540, '2026-05-18 08:00:00.000', '2026-05-18 08:00:00.000'),
  (1007, 'posts/class-run.jpg', 'sunny-parent', 'class-run.jpg', 'image/jpeg', 23100, REPEAT('1', 64), 'POST', 1200, 900, '2026-05-18 08:00:00.000', '2026-05-18 08:00:00.000'),
  (1008, 'proofs/jump-rope-1.jpg', 'sunny-parent', 'jump-rope-1.jpg', 'image/jpeg', 18800, REPEAT('2', 64), 'TASK_PROOF', 1200, 900, '2026-05-18 08:00:00.000', '2026-05-18 08:00:00.000'),
  (1009, 'proofs/reading-1.jpg', 'sunny-parent', 'reading-1.jpg', 'image/jpeg', 17654, REPEAT('3', 64), 'TASK_PROOF', 1200, 900, '2026-05-18 08:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `accounts`
(`id`, `username`, `display_name`, `password_hash`, `phone`, `email`, `wechat_open_id`, `wechat_union_id`, `avatar_asset_id`, `status`, `is_phone_verified`, `last_login_at`, `created_at`, `updated_at`)
VALUES
  (2001, 'parent.chen', '陈女士', 'plain:123456', '13800000001', 'parent.chen@example.com', 'wx_open_parent_chen', 'wx_union_family_chen', 1001, 'ACTIVE', 1, '2026-05-18 07:55:00.000', '2026-05-15 09:00:00.000', '2026-05-18 07:55:00.000'),
  (2002, 'teacher.lin', '林老师', 'plain:123456', '13800000002', 'teacher.lin@example.com', NULL, NULL, NULL, 'ACTIVE', 1, '2026-05-18 07:40:00.000', '2026-05-14 09:00:00.000', '2026-05-18 07:40:00.000'),
  (2003, 'admin.ops', '运营管理员', 'plain:123456', '13800000003', 'admin.ops@example.com', NULL, NULL, NULL, 'ACTIVE', 1, '2026-05-18 07:20:00.000', '2026-05-14 09:00:00.000', '2026-05-18 07:20:00.000');

INSERT INTO `account_roles` (`account_id`, `role`, `granted_by_account_id`, `granted_at`, `is_primary`) VALUES
  (2001, 'PARENT', NULL, '2026-05-15 09:00:00.000', 1),
  (2002, 'TEACHER', 2003, '2026-05-15 09:10:00.000', 1),
  (2003, 'ADMIN', NULL, '2026-05-14 09:00:00.000', 1);

INSERT INTO `parent_profiles` (`id`, `account_id`, `relation_label`, `default_relation`, `remark`, `created_at`, `updated_at`) VALUES
  (3001, 2001, '妈妈', 'MOTHER', '支持多孩子切换', '2026-05-15 09:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `teacher_profiles` (`id`, `account_id`, `teacher_no`, `real_name`, `mobile`, `title`, `subject_name`, `is_active`, `created_at`, `updated_at`) VALUES
  (3002, 2002, 'T-2026-001', '林老师', '13800000002', '班主任', '综合素养', 1, '2026-05-14 09:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `schools` (`id`, `code`, `name`, `city_name`, `district_name`, `address`, `created_at`, `updated_at`) VALUES
  (4001, 'SCH-SZ-001', '阳光实验小学', '深圳', '南山', '南山大道 88 号', '2026-05-14 09:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `grade_levels` (`id`, `code`, `name`, `sort_order`, `created_at`, `updated_at`) VALUES
  (4101, 'GRADE_3', '三年级', 3, '2026-05-14 09:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `classrooms` (`id`, `school_id`, `grade_level_id`, `code`, `name`, `enrollment_year`, `is_graduated`, `created_at`, `updated_at`) VALUES
  (4201, 4001, 4101, 'C3-1', '三年级一班', 2026, 0, '2026-05-14 09:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `class_teachers` (`id`, `class_id`, `teacher_profile_id`, `role`, `subject_name`, `started_at`, `ended_at`) VALUES
  (4301, 4201, 3002, 'HEADTEACHER', '综合素养', '2026-02-20 08:00:00.000', NULL);

INSERT INTO `students`
(`id`, `school_id`, `current_grade_level_id`, `student_no`, `real_name`, `gender`, `birthday`, `avatar_asset_id`, `is_active`, `created_at`, `updated_at`)
VALUES
  (5001, 4001, 4101, 'S2026001', '陈小阳', 'MALE', '2017-03-12', 1002, 1, '2026-05-14 09:00:00.000', '2026-05-18 08:00:00.000'),
  (5002, 4001, 4101, 'S2026002', '陈小雨', 'FEMALE', '2018-07-08', 1003, 1, '2026-05-14 09:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `parent_child_bindings`
(`id`, `parent_account_id`, `student_id`, `relation`, `is_default`, `status`, `bound_at`, `unbound_at`, `note`)
VALUES
  (5101, 2001, 5001, 'MOTHER', 1, 'ACTIVE', '2026-05-15 09:05:00.000', NULL, '默认孩子'),
  (5102, 2001, 5002, 'MOTHER', 0, 'ACTIVE', '2026-05-15 09:05:00.000', NULL, '支持切换第二个孩子');

INSERT INTO `class_students` (`id`, `class_id`, `student_id`, `seat_no`, `joined_at`, `left_at`, `status`) VALUES
  (5201, 4201, 5001, 11, '2026-02-20 08:10:00.000', NULL, 'ACTIVE'),
  (5202, 4201, 5002, 12, '2026-02-20 08:10:00.000', NULL, 'ACTIVE');

INSERT INTO `seasons` (`id`, `code`, `name`, `description`, `status`, `starts_at`, `ends_at`, `created_at`, `updated_at`) VALUES
  (6001, 'SEASON_2026_SUMMER', '2026 夏季成长赛', '围绕运动、阅读、家务三类任务进行赛季成长。', 'ACTIVE', '2026-05-01 00:00:00.000', '2026-07-31 23:59:59.000', '2026-05-01 00:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `student_seasons`
(`id`, `student_id`, `season_id`, `class_id`, `current_star_balance`, `current_lottery_ticket_balance`, `current_growth_value_balance`, `current_rank_score`, `task_assigned_count`, `task_approved_count`, `task_rejected_count`, `pending_review_count`, `last_settled_at`, `created_at`, `updated_at`)
VALUES
  (6101, 5001, 6001, 4201, 31, 4, 90, 104, 4, 3, 0, 1, '2026-05-18 20:15:00.000', '2026-05-01 00:00:00.000', '2026-05-18 20:15:00.000'),
  (6102, 5002, 6001, 4201, 18, 2, 55, 65, 3, 1, 0, 1, '2026-05-18 07:40:00.000', '2026-05-01 00:00:00.000', '2026-05-18 19:40:00.000');

INSERT INTO `task_templates`
(`id`, `season_id`, `created_by_account_id`, `title`, `description`, `default_reward_star`, `default_reward_growth`, `default_reward_ticket`, `default_reward_rank_score`, `is_enabled`, `created_at`, `updated_at`)
VALUES
  (7001, 6001, 2002, '晨读 20 分钟', '坚持晨读并拍照打卡。', 5, 10, 1, 8, 1, '2026-05-01 00:00:00.000', '2026-05-18 08:00:00.000'),
  (7002, 6001, 2002, '跳绳 300 下', '完成运动打卡并上传视频或照片。', 6, 12, 1, 10, 1, '2026-05-01 00:00:00.000', '2026-05-18 08:00:00.000'),
  (7003, 6001, 2002, '整理书桌 15 分钟', '晚间完成家庭收纳整理并拍照。', 4, 8, 0, 6, 1, '2026-05-01 00:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `task_assignments`
(`id`, `task_template_id`, `season_id`, `class_id`, `student_id`, `created_by_account_id`, `source`, `scope`, `title`, `description`, `requires_proof`, `reward_star`, `reward_growth_value`, `reward_lottery_ticket`, `reward_rank_score`, `starts_at`, `due_at`, `status`, `published_at`, `closed_at`, `created_at`, `updated_at`)
VALUES
  (7101, 7001, 6001, 4201, NULL, 2002, 'SCHOOL', 'CLASS', '晨读 20 分钟', '全班统一晨读任务', 1, 5, 10, 1, 8, '2026-05-18 06:00:00.000', '2026-05-18 21:00:00.000', 'PUBLISHED', '2026-05-18 06:00:00.000', NULL, '2026-05-18 06:00:00.000', '2026-05-18 08:00:00.000'),
  (7102, 7002, 6001, 4201, NULL, 2002, 'SCHOOL', 'CLASS', '跳绳 300 下', '全班统一运动任务', 1, 6, 12, 1, 10, '2026-05-18 06:00:00.000', '2026-05-18 21:00:00.000', 'PUBLISHED', '2026-05-18 06:00:00.000', NULL, '2026-05-18 06:00:00.000', '2026-05-18 08:00:00.000'),
  (7103, 7003, 6001, NULL, 5001, 2001, 'FAMILY', 'STUDENT', '晚饭后整理书包', '家庭补充任务，只给陈小阳', 1, 4, 8, 0, 6, '2026-05-18 18:00:00.000', '2026-05-18 21:30:00.000', 'PUBLISHED', '2026-05-18 18:00:00.000', NULL, '2026-05-18 18:00:00.000', '2026-05-18 18:00:00.000'),
  (7104, NULL, 6001, NULL, 5002, 2001, 'FAMILY', 'STUDENT', '睡前阅读 15 分钟', '家庭自主加练任务，只给陈小雨', 1, 3, 6, 0, 5, '2026-05-18 18:30:00.000', '2026-05-18 21:30:00.000', 'PUBLISHED', '2026-05-18 18:30:00.000', NULL, '2026-05-18 18:30:00.000', '2026-05-18 18:30:00.000');

INSERT INTO `task_submissions`
(`id`, `task_assignment_id`, `season_id`, `student_id`, `submitted_by_account_id`, `attempt_no`, `proof_text`, `proof_json`, `status`, `rejection_reason`, `submitted_at`, `reviewed_at`, `created_at`, `updated_at`)
VALUES
  (7201, 7102, 6001, 5001, 2001, 1, '已完成 300 下跳绳', JSON_OBJECT('durationSec', 180, 'proofType', 'photo'), 'PENDING_REVIEW', NULL, '2026-05-18 19:30:00.000', NULL, '2026-05-18 19:30:00.000', '2026-05-18 19:30:00.000'),
  (7202, 7101, 6001, 5002, 2001, 1, '妹妹完成晨读并记录心得', JSON_OBJECT('durationMin', 20, 'proofType', 'photo'), 'APPROVED', NULL, '2026-05-18 07:10:00.000', '2026-05-18 07:40:00.000', '2026-05-18 07:10:00.000', '2026-05-18 07:40:00.000'),
  (7203, 7103, 6001, 5001, 2001, 1, '书包整理完成，已按课程分类。', JSON_OBJECT('proofType', 'photo', 'checklist', JSON_ARRAY('语文', '数学', '水杯')), 'APPROVED', NULL, '2026-05-18 20:05:00.000', '2026-05-18 20:15:00.000', '2026-05-18 20:05:00.000', '2026-05-18 20:15:00.000'),
  (7204, 7102, 6001, 5002, 2001, 1, '陈小雨也完成了 300 下跳绳。', JSON_OBJECT('durationSec', 210, 'proofType', 'photo'), 'PENDING_REVIEW', NULL, '2026-05-18 19:40:00.000', NULL, '2026-05-18 19:40:00.000', '2026-05-18 19:40:00.000');

INSERT INTO `task_submission_assets` (`submission_id`, `asset_id`, `sort_order`) VALUES
  (7201, 1008, 1),
  (7202, 1009, 1),
  (7203, 1008, 1),
  (7204, 1008, 1);

INSERT INTO `reward_items`
(`id`, `code`, `season_id`, `scope_class_id`, `cover_asset_id`, `reward_type`, `title`, `description`, `status`, `price_star`, `price_lottery_ticket`, `price_growth_value`, `stock_total`, `stock_locked`, `stock_used`, `per_child_limit`, `requires_shipping`, `requires_promise_note`, `sort_order`, `published_at`, `created_at`, `updated_at`)
VALUES
  (8001, 'VIRTUAL_BADGE_VIP', 6001, 4201, 1004, 'VIRTUAL', 'VIP 勋章', '虚拟头像挂件奖励', 'ACTIVE', 20, 0, 0, NULL, 0, 0, 1, 0, 0, 1, '2026-05-01 00:00:00.000', '2026-05-01 00:00:00.000', '2026-05-18 08:00:00.000'),
  (8002, 'PHYSICAL_LAMP', 6001, 4201, 1005, 'PHYSICAL', '护眼台灯', '实物奖励，需要发货', 'ACTIVE', 30, 2, 0, 100, 0, 4, 1, 1, 0, 2, '2026-05-01 00:00:00.000', '2026-05-01 00:00:00.000', '2026-05-18 20:00:00.000'),
  (8003, 'PROMISE_ZOO', 6001, 4201, NULL, 'FAMILY_PROMISE', '周末动物园亲子日', '家庭承诺类奖励', 'ACTIVE', 15, 0, 0, NULL, 0, 1, 1, 0, 1, 3, '2026-05-01 00:00:00.000', '2026-05-01 00:00:00.000', '2026-05-18 20:20:00.000');

INSERT INTO `reward_orders`
(`id`, `order_no`, `reward_item_id`, `student_id`, `season_id`, `parent_account_id`, `reward_type_snapshot`, `reward_title_snapshot`, `price_star_snapshot`, `price_lottery_ticket_snapshot`, `price_growth_value_snapshot`, `status`, `fulfillment_status`, `promise_note`, `shipping_address_json`, `remark`, `idempotency_key`, `approved_at`, `rejected_at`, `fulfilled_at`, `completed_at`, `created_at`, `updated_at`)
VALUES
  (8101, 'RO202605180001', 8003, 5001, 6001, 2001, 'FAMILY_PROMISE', '周末动物园亲子日', 15, 0, 0, 'APPROVED', 'WAITING', '本周末带孩子去动物园', NULL, '已通过家长审核，等待家庭兑现', 'reward-order-8101', '2026-05-18 20:20:00.000', NULL, NULL, NULL, '2026-05-18 20:00:00.000', '2026-05-18 20:20:00.000'),
  (8102, 'RO202605180002', 8002, 5002, 6001, 2001, 'PHYSICAL', '护眼台灯', 30, 2, 0, 'COMPLETED', 'CONFIRMED', NULL, JSON_OBJECT('consignee', '陈女士', 'mobile', '13800000001', 'address', '南山大道 88 号 3 栋 502'), '已发货签收', 'reward-order-8102', '2026-05-17 10:00:00.000', NULL, '2026-05-17 12:00:00.000', '2026-05-17 18:00:00.000', '2026-05-17 09:20:00.000', '2026-05-17 18:00:00.000');

INSERT INTO `approval_tickets`
(`id`, `ticket_no`, `ticket_type`, `task_submission_id`, `reward_order_id`, `student_id`, `parent_account_id`, `status`, `current_step`, `submitted_at`, `decided_at`, `decided_by_account_id`, `decision_note`, `snapshot_json`, `created_at`, `updated_at`)
VALUES
  (8201, 'AT202605180001', 'TASK_SUBMISSION', 7201, NULL, 5001, 2001, 'PENDING', 'parent_review', '2026-05-18 19:30:00.000', NULL, NULL, NULL, JSON_OBJECT('taskTitle', '跳绳 300 下', 'studentName', '陈小阳'), '2026-05-18 19:30:00.000', '2026-05-18 19:30:00.000'),
  (8202, 'AT202605180002', 'REWARD_ORDER', NULL, 8101, 5001, 2001, 'APPROVED', 'parent_review', '2026-05-18 20:00:00.000', '2026-05-18 20:20:00.000', 2001, '家庭承诺奖励通过，周末兑现', JSON_OBJECT('rewardTitle', '周末动物园亲子日', 'studentName', '陈小阳'), '2026-05-18 20:00:00.000', '2026-05-18 20:20:00.000'),
  (8203, 'AT202605170001', 'TASK_SUBMISSION', 7202, NULL, 5002, 2001, 'APPROVED', 'parent_review', '2026-05-18 07:10:00.000', '2026-05-18 07:40:00.000', 2001, '完成质量好', JSON_OBJECT('taskTitle', '晨读 20 分钟', 'studentName', '陈小雨'), '2026-05-18 07:10:00.000', '2026-05-18 07:40:00.000'),
  (8204, 'AT202605180003', 'TASK_SUBMISSION', 7203, NULL, 5001, 2001, 'APPROVED', 'parent_review', '2026-05-18 20:05:00.000', '2026-05-18 20:15:00.000', 2001, '整理细致，给予成长奖励', JSON_OBJECT('taskTitle', '晚饭后整理书包', 'studentName', '陈小阳'), '2026-05-18 20:05:00.000', '2026-05-18 20:15:00.000'),
  (8205, 'AT202605180004', 'TASK_SUBMISSION', 7204, NULL, 5002, 2001, 'PENDING', 'parent_review', '2026-05-18 19:40:00.000', NULL, NULL, NULL, JSON_OBJECT('taskTitle', '跳绳 300 下', 'studentName', '陈小雨'), '2026-05-18 19:40:00.000', '2026-05-18 19:40:00.000');

INSERT INTO `approval_action_logs`
(`id`, `ticket_id`, `actor_account_id`, `action`, `from_status`, `to_status`, `note`, `snapshot_json`, `created_at`)
VALUES
  (8301, 8201, 2001, 'SUBMITTED', NULL, 'PENDING', '等待审核', NULL, '2026-05-18 19:30:00.000'),
  (8302, 8202, 2001, 'SUBMITTED', NULL, 'PENDING', '发起家庭承诺奖励审核', NULL, '2026-05-18 20:00:00.000'),
  (8303, 8203, 2001, 'SUBMITTED', NULL, 'PENDING', '提交晨读任务', NULL, '2026-05-18 07:10:00.000'),
  (8304, 8203, 2001, 'APPROVED', 'PENDING', 'APPROVED', '审核通过', JSON_OBJECT('starDelta', 5, 'growthDelta', 10, 'ticketDelta', 1, 'rankDelta', 8), '2026-05-18 07:40:00.000'),
  (8305, 8204, 2001, 'SUBMITTED', NULL, 'PENDING', '提交整理书包任务', NULL, '2026-05-18 20:05:00.000'),
  (8306, 8204, 2001, 'APPROVED', 'PENDING', 'APPROVED', '家庭补充任务通过', JSON_OBJECT('starDelta', 4, 'growthDelta', 8, 'ticketDelta', 0, 'rankDelta', 6), '2026-05-18 20:15:00.000'),
  (8307, 8202, 2001, 'APPROVED', 'PENDING', 'APPROVED', '承诺奖励审核通过', JSON_OBJECT('starCost', 15), '2026-05-18 20:20:00.000'),
  (8308, 8205, 2001, 'SUBMITTED', NULL, 'PENDING', '妹妹提交了跳绳任务', NULL, '2026-05-18 19:40:00.000');

INSERT INTO `growth_settlements`
(`id`, `settlement_no`, `approval_ticket_id`, `student_season_id`, `student_id`, `season_id`, `source_type`, `source_id`, `status`, `total_star_delta`, `total_lottery_ticket_delta`, `total_growth_value_delta`, `total_rank_score_delta`, `rollback_of_settlement_id`, `idempotency_key`, `applied_at`, `rolled_back_at`, `created_at`)
VALUES
  (8401, 'GS202605180001', 8203, 6102, 5002, 6001, 'TASK_APPROVAL', 7202, 'APPLIED', 5, 1, 10, 8, NULL, 'growth-settlement-8401', '2026-05-18 07:40:00.000', NULL, '2026-05-18 07:40:00.000'),
  (8402, 'GS202605180002', 8204, 6101, 5001, 6001, 'TASK_APPROVAL', 7203, 'APPLIED', 4, 0, 8, 6, NULL, 'growth-settlement-8402', '2026-05-18 20:15:00.000', NULL, '2026-05-18 20:15:00.000'),
  (8403, 'GS202605180003', 8202, 6101, 5001, 6001, 'REWARD_REDEEM', 8101, 'APPLIED', -15, 0, 0, 0, NULL, 'growth-settlement-8403', '2026-05-18 20:20:00.000', NULL, '2026-05-18 20:20:00.000');

INSERT INTO `growth_ledger_entries`
(`id`, `student_season_id`, `settlement_id`, `student_id`, `season_id`, `asset_type`, `delta_value`, `balance_before`, `balance_after`, `source_type`, `source_id`, `idempotency_key`, `occurred_at`)
VALUES
  (8501, 6102, 8401, 5002, 6001, 'STAR', 5, 13, 18, 'TASK_APPROVAL', 7202, 'gle-8401-star', '2026-05-18 07:40:00.000'),
  (8502, 6102, 8401, 5002, 6001, 'LOTTERY_TICKET', 1, 1, 2, 'TASK_APPROVAL', 7202, 'gle-8401-ticket', '2026-05-18 07:40:00.000'),
  (8503, 6102, 8401, 5002, 6001, 'GROWTH_VALUE', 10, 45, 55, 'TASK_APPROVAL', 7202, 'gle-8401-growth', '2026-05-18 07:40:00.000'),
  (8504, 6102, 8401, 5002, 6001, 'RANK_SCORE', 8, 57, 65, 'TASK_APPROVAL', 7202, 'gle-8401-rank', '2026-05-18 07:40:00.000'),
  (8505, 6101, 8402, 5001, 6001, 'STAR', 4, 42, 46, 'TASK_APPROVAL', 7203, 'gle-8402-star', '2026-05-18 20:15:00.000'),
  (8506, 6101, 8402, 5001, 6001, 'GROWTH_VALUE', 8, 82, 90, 'TASK_APPROVAL', 7203, 'gle-8402-growth', '2026-05-18 20:15:00.000'),
  (8507, 6101, 8402, 5001, 6001, 'RANK_SCORE', 6, 98, 104, 'TASK_APPROVAL', 7203, 'gle-8402-rank', '2026-05-18 20:15:00.000'),
  (8508, 6101, 8403, 5001, 6001, 'STAR', -15, 46, 31, 'REWARD_REDEEM', 8101, 'gle-8403-star', '2026-05-18 20:20:00.000');

INSERT INTO `leaderboard_snapshots`
(`id`, `season_id`, `class_id`, `board_type`, `period_key`, `version`, `status`, `total_participants`, `snapshot_at`, `created_at`)
VALUES
  (8601, 6001, 4201, 'CLASS_SEASON_STAR', '2026-05-18', 1, 'READY', 2, '2026-05-18 20:25:00.000', '2026-05-18 20:25:00.000'),
  (8602, 6001, 4201, 'CLASS_SEASON_RANK_SCORE', '2026-05-18', 1, 'READY', 2, '2026-05-18 20:25:00.000', '2026-05-18 20:25:00.000');

INSERT INTO `leaderboard_snapshot_entries`
(`id`, `snapshot_id`, `student_season_id`, `class_id`, `student_id`, `rank_position`, `score_value`, `star_balance`, `growth_value`, `lottery_ticket`, `rank_score`, `delta_rank`, `created_at`)
VALUES
  (8701, 8601, 6101, 4201, 5001, 1, 31, 31, 90, 4, 104, 1, '2026-05-18 20:25:00.000'),
  (8702, 8601, 6102, 4201, 5002, 2, 18, 18, 55, 2, 65, -1, '2026-05-18 20:25:00.000'),
  (8703, 8602, 6101, 4201, 5001, 1, 104, 31, 90, 4, 104, 1, '2026-05-18 20:25:00.000'),
  (8704, 8602, 6102, 4201, 5002, 2, 65, 18, 55, 2, 65, -1, '2026-05-18 20:25:00.000');

INSERT INTO `feed_posts`
(`id`, `class_id`, `season_id`, `author_account_id`, `author_student_id`, `post_type`, `visibility`, `moderation_status`, `title`, `content`, `like_count`, `comment_count`, `last_interacted_at`, `is_pinned`, `published_at`, `deleted_at`, `created_at`, `updated_at`)
VALUES
  (8801, 4201, 6001, 2002, NULL, 'CLASS_DYNAMIC', 'CLASS_ONLY', 'APPROVED', '晨跑打卡', '今天全班晨跑完成度很高，继续保持。', 1, 1, '2026-05-18 08:10:00.000', 1, '2026-05-18 08:00:00.000', NULL, '2026-05-18 08:00:00.000', '2026-05-18 08:10:00.000');

INSERT INTO `feed_post_assets` (`post_id`, `asset_id`, `sort_order`) VALUES
  (8801, 1007, 1);

INSERT INTO `feed_comments`
(`id`, `post_id`, `class_id`, `parent_comment_id`, `root_comment_id`, `author_account_id`, `author_student_id`, `moderation_status`, `content`, `like_count`, `reply_count`, `created_at`, `deleted_at`)
VALUES
  (8901, 8801, 4201, NULL, NULL, 2001, 5001, 'APPROVED', '孩子回家还在说今天跑步很开心。', 1, 0, '2026-05-18 08:08:00.000', NULL);

INSERT INTO `post_likes` (`id`, `post_id`, `account_id`, `student_id`, `created_at`) VALUES
  (9001, 8801, 2001, 5001, '2026-05-18 08:06:00.000');

INSERT INTO `comment_likes` (`id`, `comment_id`, `account_id`, `student_id`, `created_at`) VALUES
  (9101, 8901, 2002, NULL, '2026-05-18 08:10:00.000');

INSERT INTO `knowledge_categories` (`id`, `code`, `name`, `sort_order`, `is_enabled`, `created_at`, `updated_at`) VALUES
  (9201, 'FAMILY_EDU', '家庭教育', 1, 1, '2026-05-01 00:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `knowledge_contents`
(`id`, `category_id`, `cover_asset_id`, `title`, `summary`, `body_json`, `status`, `is_featured`, `sort_order`, `published_at`, `created_at`, `updated_at`)
VALUES
  (9301, 9201, 1006, '亲子共读 5 个高质量提问方式', '帮助家长在陪读时建立高质量互动。', JSON_OBJECT('blocks', JSON_ARRAY(JSON_OBJECT('type', 'paragraph', 'text', '围绕故事情节、情绪和选择进行提问。'))), 'PUBLISHED', 1, 1, '2026-05-10 08:00:00.000', '2026-05-10 08:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `reward_order_status_logs`
(`id`, `reward_order_id`, `actor_account_id`, `from_status`, `to_status`, `note`, `payload_json`, `created_at`)
VALUES
  (9401, 8102, 2001, NULL, 'PENDING', '发起兑换', NULL, '2026-05-17 09:20:00.000'),
  (9402, 8102, 2001, 'PENDING', 'APPROVED', '家长审核通过', NULL, '2026-05-17 10:00:00.000'),
  (9403, 8102, 2003, 'APPROVED', 'FULFILLING', '运营发货中', NULL, '2026-05-17 11:00:00.000'),
  (9404, 8102, 2003, 'FULFILLING', 'SHIPPED', '顺丰发货', JSON_OBJECT('expressNo', 'SF12345678'), '2026-05-17 12:00:00.000'),
  (9405, 8102, 2001, 'SHIPPED', 'COMPLETED', '已确认收货', NULL, '2026-05-17 18:00:00.000'),
  (9406, 8101, 2001, NULL, 'PENDING', '发起承诺奖励兑换', NULL, '2026-05-18 20:00:00.000'),
  (9407, 8101, 2001, 'PENDING', 'APPROVED', '家长审核通过，等待履约', JSON_OBJECT('promiseDate', '2026-05-24'), '2026-05-18 20:20:00.000');

INSERT INTO `notification_messages`
(`id`, `recipient_account_id`, `recipient_student_id`, `type`, `title`, `content`, `biz_type`, `biz_id`, `status`, `read_at`, `created_at`)
VALUES
  (9501, 2001, 5001, 'AUDIT', '任务待审核', '陈小阳提交了“跳绳 300 下”，等待你审核。', 'approval_ticket', 8201, 'UNREAD', NULL, '2026-05-18 19:31:00.000'),
  (9502, 2001, 5001, 'REWARD', '奖励审核通过', '“周末动物园亲子日”已审核通过，等待家庭兑现。', 'approval_ticket', 8202, 'UNREAD', NULL, '2026-05-18 20:21:00.000'),
  (9503, 2001, 5001, 'SOCIAL', '班级动态有新互动', '你的班级动态评论收到了老师点赞。', 'feed_comment', 8901, 'READ', '2026-05-18 08:20:00.000', '2026-05-18 08:10:30.000'),
  (9504, 2001, 5001, 'SEASON', '成长值已结算', '“晚饭后整理书包”任务已结算 4 星与 8 成长值。', 'growth_settlement', 8402, 'READ', '2026-05-18 20:18:00.000', '2026-05-18 20:15:30.000'),
  (9505, 2001, 5002, 'REWARD', '商城兑换已完成', '护眼台灯已确认收货，继续加油。', 'reward_order', 8102, 'READ', '2026-05-17 18:10:00.000', '2026-05-17 18:00:30.000'),
  (9506, 2001, 5002, 'AUDIT', '任务待审核', '陈小雨提交了“跳绳 300 下”，等待你审核。', 'approval_ticket', 8205, 'UNREAD', NULL, '2026-05-18 19:41:00.000');

INSERT INTO `system_settings`
(`id`, `setting_key`, `value_type`, `value_json`, `description`, `created_at`, `updated_at`)
VALUES
  (9601, 'pagination.default_page_size', 'NUMBER', CAST('20' AS JSON), '统一分页默认每页条数', '2026-05-01 00:00:00.000', '2026-05-18 08:00:00.000'),
  (9602, 'pagination.max_page_size', 'NUMBER', CAST('100' AS JSON), '统一分页最大每页条数', '2026-05-01 00:00:00.000', '2026-05-18 08:00:00.000'),
  (9603, 'social.comment.moderation_enabled', 'BOOLEAN', CAST('true' AS JSON), '评论默认走内容风控', '2026-05-01 00:00:00.000', '2026-05-18 08:00:00.000'),
  (9604, 'leaderboard.snapshot.cache_ttl_seconds', 'NUMBER', CAST('300' AS JSON), '榜单快照 Redis 缓存 TTL', '2026-05-01 00:00:00.000', '2026-05-18 08:00:00.000'),
  (9605, 'approval.pending.cache_ttl_seconds', 'NUMBER', CAST('60' AS JSON), '待审核列表 Redis 缓存 TTL', '2026-05-01 00:00:00.000', '2026-05-18 08:00:00.000');

INSERT INTO `domain_event_outbox`
(`id`, `event_type`, `aggregate_type`, `aggregate_id`, `payload_json`, `status`, `available_at`, `processed_at`, `retry_count`, `last_error`, `created_by_account_id`, `created_at`, `updated_at`)
VALUES
  (9701, 'task.submission.pending_review', 'approval_ticket', '8201', JSON_OBJECT('ticketId', 8201, 'studentId', 5001, 'seasonId', 6001), 'PENDING', '2026-05-18 19:31:00.000', NULL, 0, NULL, 2001, '2026-05-18 19:31:00.000', '2026-05-18 19:31:00.000'),
  (9702, 'reward.order.approved', 'approval_ticket', '8202', JSON_OBJECT('ticketId', 8202, 'studentId', 5001, 'seasonId', 6001, 'orderId', 8101), 'PENDING', '2026-05-18 20:21:00.000', NULL, 0, NULL, 2001, '2026-05-18 20:21:00.000', '2026-05-18 20:21:00.000'),
  (9703, 'growth.settlement.applied', 'growth_settlement', '8402', JSON_OBJECT('settlementId', 8402, 'studentId', 5001, 'seasonId', 6001, 'starDelta', 4, 'growthDelta', 8), 'SUCCEEDED', '2026-05-18 20:15:01.000', '2026-05-18 20:15:02.000', 0, NULL, 2001, '2026-05-18 20:15:01.000', '2026-05-18 20:15:02.000'),
  (9704, 'task.submission.pending_review', 'approval_ticket', '8205', JSON_OBJECT('ticketId', 8205, 'studentId', 5002, 'seasonId', 6001), 'PENDING', '2026-05-18 19:41:00.000', NULL, 0, NULL, 2001, '2026-05-18 19:41:00.000', '2026-05-18 19:41:00.000');

INSERT INTO `media_assets`
(`id`, `object_key`, `bucket`, `file_name`, `mime_type`, `file_size`, `checksum_sha256`, `purpose`, `width`, `height`, `created_at`, `updated_at`)
VALUES
  (1010, 'coffee/products/americano.png', 'sunny-parent', 'americano.png', 'image/png', 14230, REPEAT('4', 64), 'ICON', 800, 800, '2026-05-18 09:00:00.000', '2026-05-18 09:00:00.000'),
  (1011, 'coffee/products/latte.png', 'sunny-parent', 'latte.png', 'image/png', 15320, REPEAT('5', 64), 'ICON', 800, 800, '2026-05-18 09:00:00.000', '2026-05-18 09:00:00.000'),
  (1012, 'coffee/products/orange-americano.png', 'sunny-parent', 'orange-americano.png', 'image/png', 14980, REPEAT('6', 64), 'ICON', 800, 800, '2026-05-18 09:00:00.000', '2026-05-18 09:00:00.000'),
  (1013, 'coffee/products/croissant.png', 'sunny-parent', 'croissant.png', 'image/png', 12660, REPEAT('7', 64), 'ICON', 800, 800, '2026-05-18 09:00:00.000', '2026-05-18 09:00:00.000');

INSERT INTO `accounts`
(`id`, `username`, `display_name`, `password_hash`, `phone`, `email`, `wechat_open_id`, `wechat_union_id`, `avatar_asset_id`, `status`, `is_phone_verified`, `last_login_at`, `created_at`, `updated_at`)
VALUES
  (2004, 'coffee.admin', '咖啡店管理员', 'plain:123456', '13800000004', 'coffee.admin@example.com', NULL, NULL, NULL, 'ACTIVE', 1, '2026-05-18 09:05:00.000', '2026-05-17 09:00:00.000', '2026-05-18 09:05:00.000');

INSERT INTO `account_roles` (`account_id`, `role`, `granted_by_account_id`, `granted_at`, `is_primary`) VALUES
  (2004, 'ADMIN', 2003, '2026-05-17 09:00:00.000', 1);

INSERT INTO `coffee_stores`
(`id`, `code`, `name`, `phone`, `address`, `status`, `currency_code`, `business_hours_json`, `pickup_prefix`, `pickup_sequence_padding`, `created_at`, `updated_at`)
VALUES
  (10001, 'STORE_COFFEE_SZ001', '一号码头咖啡', '0755-88886666', '深圳市南山区科苑路 66 号首层 101', 'ACTIVE', 'CNY', JSON_OBJECT('weekday', '08:00-21:30', 'weekend', '09:00-22:00'), 'A', 3, '2026-05-17 09:00:00.000', '2026-05-18 09:00:00.000');

INSERT INTO `coffee_store_administrators`
(`id`, `store_id`, `account_id`, `employee_code`, `is_active`, `created_at`, `updated_at`)
VALUES
  (10101, 10001, 2004, 'OPS-COFFEE-001', 1, '2026-05-17 09:05:00.000', '2026-05-18 09:00:00.000');

INSERT INTO `coffee_store_tables`
(`id`, `store_id`, `code`, `name`, `area_label`, `capacity`, `sort_order`, `is_default`, `is_active`, `created_at`, `updated_at`)
VALUES
  (10201, 10001, 'T01', '1号桌', '大厅', 2, 1, 1, 1, '2026-05-17 09:10:00.000', '2026-05-18 09:00:00.000'),
  (10202, 10001, 'T02', '2号桌', '大厅', 4, 2, 0, 1, '2026-05-17 09:10:00.000', '2026-05-18 09:00:00.000'),
  (10203, 10001, 'T03', '3号桌', '窗边', 2, 3, 0, 1, '2026-05-17 09:10:00.000', '2026-05-18 09:00:00.000'),
  (10204, 10001, 'T04', '4号桌', '窗边', 4, 4, 0, 1, '2026-05-17 09:10:00.000', '2026-05-18 09:00:00.000'),
  (10205, 10001, 'T05', '5号桌', '包间', 6, 5, 0, 1, '2026-05-17 09:10:00.000', '2026-05-18 09:00:00.000'),
  (10206, 10001, 'T06', '6号桌', '露台', 2, 6, 0, 1, '2026-05-17 09:10:00.000', '2026-05-18 09:00:00.000');

INSERT INTO `coffee_categories`
(`id`, `store_id`, `code`, `name`, `sort_order`, `is_enabled`, `created_at`, `updated_at`)
VALUES
  (10301, 10001, 'CLASSIC_COFFEE', '经典咖啡', 1, 1, '2026-05-17 09:20:00.000', '2026-05-18 09:00:00.000'),
  (10302, 10001, 'SPECIAL_DRINK', '特调饮品', 2, 1, '2026-05-17 09:20:00.000', '2026-05-18 09:00:00.000'),
  (10303, 10001, 'BAKERY', '烘焙轻食', 3, 1, '2026-05-17 09:20:00.000', '2026-05-18 09:00:00.000');

INSERT INTO `coffee_spec_groups`
(`id`, `store_id`, `code`, `name`, `selection_mode`, `description`, `is_enabled`, `sort_order`, `created_at`, `updated_at`)
VALUES
  (10401, 10001, 'CUP_SIZE', '杯型', 'SINGLE', '支持中杯和大杯切换', 1, 1, '2026-05-17 09:30:00.000', '2026-05-18 09:00:00.000'),
  (10402, 10001, 'SUGAR_LEVEL', '糖度', 'SINGLE', '默认标准糖，可切换无糖', 1, 2, '2026-05-17 09:30:00.000', '2026-05-18 09:00:00.000'),
  (10403, 10001, 'TEMPERATURE', '冷热', 'SINGLE', '支持冰饮或热饮', 1, 3, '2026-05-17 09:30:00.000', '2026-05-18 09:00:00.000'),
  (10404, 10001, 'TOPPING', '加料', 'MULTIPLE', '奶油、燕麦奶等加料', 1, 4, '2026-05-17 09:30:00.000', '2026-05-18 09:00:00.000');

INSERT INTO `coffee_spec_items`
(`id`, `group_id`, `code`, `name`, `price_delta`, `is_default`, `is_enabled`, `sort_order`, `created_at`, `updated_at`)
VALUES
  (10501, 10401, 'MEDIUM', '中杯', 0.00, 1, 1, 1, '2026-05-17 09:35:00.000', '2026-05-18 09:00:00.000'),
  (10502, 10401, 'LARGE', '大杯', 4.00, 0, 1, 2, '2026-05-17 09:35:00.000', '2026-05-18 09:00:00.000'),
  (10503, 10402, 'NO_SUGAR', '无糖', 0.00, 0, 1, 1, '2026-05-17 09:35:00.000', '2026-05-18 09:00:00.000'),
  (10504, 10402, 'STANDARD_SUGAR', '标准糖', 0.00, 1, 1, 2, '2026-05-17 09:35:00.000', '2026-05-18 09:00:00.000'),
  (10505, 10403, 'ICED', '冰', 0.00, 1, 1, 1, '2026-05-17 09:35:00.000', '2026-05-18 09:00:00.000'),
  (10506, 10403, 'HOT', '热', 0.00, 0, 1, 2, '2026-05-17 09:35:00.000', '2026-05-18 09:00:00.000'),
  (10507, 10404, 'EXTRA_SHOT', '加浓缩', 3.00, 0, 1, 1, '2026-05-17 09:35:00.000', '2026-05-18 09:00:00.000'),
  (10508, 10404, 'OAT_MILK', '燕麦奶', 4.00, 0, 1, 2, '2026-05-17 09:35:00.000', '2026-05-18 09:00:00.000'),
  (10509, 10404, 'WHIPPED_CREAM', '奶油顶', 2.00, 0, 1, 3, '2026-05-17 09:35:00.000', '2026-05-18 09:00:00.000');

INSERT INTO `coffee_products`
(`id`, `store_id`, `category_id`, `image_asset_id`, `code`, `name`, `description`, `status`, `base_price`, `stock_quantity`, `sold_count`, `sort_order`, `is_recommend`, `created_at`, `updated_at`)
VALUES
  (10601, 10001, 10301, 1010, 'AMERICANO', '美式咖啡', '门店基础款，支持冷热与杯型切换。', 'ACTIVE', 18.00, 500, 68, 1, 1, '2026-05-17 09:40:00.000', '2026-05-18 09:00:00.000'),
  (10602, 10001, 10301, 1011, 'CAFFE_LATTE', '拿铁', '支持糖度、冷热与加料配置。', 'ACTIVE', 26.00, 420, 92, 2, 1, '2026-05-17 09:40:00.000', '2026-05-18 09:00:00.000'),
  (10603, 10001, 10302, 1012, 'ORANGE_AMERICANO', '橙C美式', '果香特调，默认冰饮。', 'ACTIVE', 30.00, 260, 35, 1, 0, '2026-05-17 09:40:00.000', '2026-05-18 09:00:00.000'),
  (10604, 10001, 10303, 1013, 'BUTTER_CROISSANT', '黄油可颂', '每日现烤，适合搭配咖啡。', 'ACTIVE', 16.00, 180, 41, 1, 0, '2026-05-17 09:40:00.000', '2026-05-18 09:00:00.000');

INSERT INTO `coffee_product_spec_bindings`
(`id`, `product_id`, `spec_group_id`, `is_required`, `min_selections`, `max_selections`, `sort_order`, `created_at`, `updated_at`)
VALUES
  (10701, 10601, 10401, 1, 1, 1, 1, '2026-05-17 09:45:00.000', '2026-05-18 09:00:00.000'),
  (10702, 10601, 10403, 1, 1, 1, 2, '2026-05-17 09:45:00.000', '2026-05-18 09:00:00.000'),
  (10703, 10601, 10404, 0, 0, 2, 3, '2026-05-17 09:45:00.000', '2026-05-18 09:00:00.000'),
  (10704, 10602, 10401, 1, 1, 1, 1, '2026-05-17 09:45:00.000', '2026-05-18 09:00:00.000'),
  (10705, 10602, 10402, 1, 1, 1, 2, '2026-05-17 09:45:00.000', '2026-05-18 09:00:00.000'),
  (10706, 10602, 10403, 1, 1, 1, 3, '2026-05-17 09:45:00.000', '2026-05-18 09:00:00.000'),
  (10707, 10602, 10404, 0, 0, 2, 4, '2026-05-17 09:45:00.000', '2026-05-18 09:00:00.000'),
  (10708, 10603, 10401, 1, 1, 1, 1, '2026-05-17 09:45:00.000', '2026-05-18 09:00:00.000'),
  (10709, 10603, 10402, 1, 1, 1, 2, '2026-05-17 09:45:00.000', '2026-05-18 09:00:00.000'),
  (10710, 10603, 10404, 0, 0, 2, 3, '2026-05-17 09:45:00.000', '2026-05-18 09:00:00.000');

INSERT INTO `coffee_daily_sequences`
(`id`, `store_id`, `sequence_type`, `business_date`, `current_value`, `created_at`, `updated_at`)
VALUES
  (10801, 10001, 'PICKUP_NUMBER', '2026-05-17', 18, '2026-05-17 09:00:00.000', '2026-05-17 20:30:00.000'),
  (10802, 10001, 'PICKUP_NUMBER', '2026-05-18', 23, '2026-05-18 08:00:00.000', '2026-05-18 20:10:00.000');

INSERT INTO `coffee_orders`
(`id`, `order_no`, `store_id`, `table_id`, `created_by_account_id`, `fulfillment_type`, `status`, `payment_status`, `refund_status`, `business_date`, `pickup_sequence`, `pickup_code`, `table_no_snapshot`, `customer_note`, `item_count`, `subtotal_amount`, `spec_amount`, `total_amount`, `paid_amount`, `refunded_amount`, `placed_at`, `started_preparing_at`, `completed_at`, `cancelled_at`, `refunded_at`, `created_at`, `updated_at`)
VALUES
  (10901, 'CO202605180001', 10001, 10201, 2004, 'DINE_IN', 'COMPLETED', 'PAID', 'NONE', '2026-05-18', 21, 'A021', 'T01', '少冰，尽快出餐', 3, 60.00, 7.00, 67.00, 67.00, 0.00, '2026-05-18 10:12:00.000', '2026-05-18 10:14:00.000', '2026-05-18 10:22:00.000', NULL, NULL, '2026-05-18 10:12:00.000', '2026-05-18 10:22:00.000'),
  (10902, 'CO202605180002', 10001, NULL, 2004, 'TAKEAWAY', 'PREPARING', 'PAID', 'NONE', '2026-05-18', 22, 'A022', NULL, '外带打包', 3, 52.00, 13.00, 65.00, 65.00, 0.00, '2026-05-18 10:28:00.000', '2026-05-18 10:30:00.000', NULL, NULL, NULL, '2026-05-18 10:28:00.000', '2026-05-18 10:30:00.000'),
  (10903, 'CO202605180003', 10001, 10203, 2004, 'DINE_IN', 'REFUNDED', 'REFUNDED', 'FULL', '2026-05-18', 23, 'A023', 'T03', '顾客改单后全额退', 1, 26.00, 4.00, 30.00, 30.00, 30.00, '2026-05-18 11:05:00.000', NULL, NULL, NULL, '2026-05-18 11:20:00.000', '2026-05-18 11:05:00.000', '2026-05-18 11:20:00.000');

INSERT INTO `coffee_order_items`
(`id`, `order_id`, `product_id`, `product_code_snapshot`, `product_name_snapshot`, `base_price_snapshot`, `quantity`, `spec_price_snapshot`, `unit_price_snapshot`, `line_total_amount`, `remark`, `created_at`)
VALUES
  (11001, 10901, 10602, 'CAFFE_LATTE', '拿铁', 26.00, 1, 6.00, 32.00, 32.00, '大杯燕麦奶', '2026-05-18 10:12:10.000'),
  (11002, 10901, 10601, 'AMERICANO', '美式咖啡', 18.00, 1, 1.00, 19.00, 19.00, '中杯加浓缩', '2026-05-18 10:12:20.000'),
  (11003, 10901, 10604, 'BUTTER_CROISSANT', '黄油可颂', 16.00, 1, 0.00, 16.00, 16.00, NULL, '2026-05-18 10:12:30.000'),
  (11004, 10902, 10601, 'AMERICANO', '美式咖啡', 18.00, 1, 3.00, 21.00, 21.00, '大杯', '2026-05-18 10:28:10.000'),
  (11005, 10902, 10604, 'BUTTER_CROISSANT', '黄油可颂', 16.00, 1, 0.00, 16.00, 16.00, NULL, '2026-05-18 10:28:20.000'),
  (11006, 10902, 10601, 'AMERICANO', '美式咖啡', 18.00, 1, 10.00, 28.00, 28.00, '大杯加浓缩+燕麦奶', '2026-05-18 10:28:30.000'),
  (11007, 10903, 10602, 'CAFFE_LATTE', '拿铁', 26.00, 1, 4.00, 30.00, 30.00, '大杯', '2026-05-18 11:05:10.000');

INSERT INTO `coffee_order_item_spec_snapshots`
(`id`, `order_item_id`, `spec_group_id`, `spec_item_id`, `group_name_snapshot`, `item_name_snapshot`, `price_delta_snapshot`, `sort_order`, `created_at`)
VALUES
  (11101, 11001, 10401, 10502, '杯型', '大杯', 4.00, 1, '2026-05-18 10:12:11.000'),
  (11102, 11001, 10402, 10504, '糖度', '标准糖', 0.00, 2, '2026-05-18 10:12:11.000'),
  (11103, 11001, 10403, 10506, '冷热', '热', 0.00, 3, '2026-05-18 10:12:11.000'),
  (11104, 11001, 10404, 10508, '加料', '燕麦奶', 4.00, 4, '2026-05-18 10:12:11.000'),
  (11105, 11002, 10401, 10501, '杯型', '中杯', 0.00, 1, '2026-05-18 10:12:21.000'),
  (11106, 11002, 10403, 10505, '冷热', '冰', 0.00, 2, '2026-05-18 10:12:21.000'),
  (11107, 11002, 10404, 10507, '加料', '加浓缩', 3.00, 3, '2026-05-18 10:12:21.000'),
  (11108, 11004, 10401, 10502, '杯型', '大杯', 4.00, 1, '2026-05-18 10:28:11.000'),
  (11109, 11004, 10403, 10505, '冷热', '冰', 0.00, 2, '2026-05-18 10:28:11.000'),
  (11110, 11005, NULL, NULL, '规格', '标准', 0.00, 1, '2026-05-18 10:28:21.000'),
  (11111, 11006, 10401, 10502, '杯型', '大杯', 4.00, 1, '2026-05-18 10:28:31.000'),
  (11112, 11006, 10403, 10505, '冷热', '冰', 0.00, 2, '2026-05-18 10:28:31.000'),
  (11113, 11006, 10404, 10507, '加料', '加浓缩', 3.00, 3, '2026-05-18 10:28:31.000'),
  (11114, 11006, 10404, 10508, '加料', '燕麦奶', 4.00, 4, '2026-05-18 10:28:31.000'),
  (11115, 11007, 10401, 10502, '杯型', '大杯', 4.00, 1, '2026-05-18 11:05:11.000'),
  (11116, 11007, 10402, 10504, '糖度', '标准糖', 0.00, 2, '2026-05-18 11:05:11.000'),
  (11117, 11007, 10403, 10506, '冷热', '热', 0.00, 3, '2026-05-18 11:05:11.000');

INSERT INTO `coffee_payment_records`
(`id`, `order_id`, `operated_by_account_id`, `payment_method`, `status`, `amount`, `transaction_no`, `channel_reference`, `paid_at`, `remark`, `created_at`, `updated_at`)
VALUES
  (11201, 10901, 2004, 'VIRTUAL', 'PAID', 67.00, 'VP202605180001', 'virtual-payment-10901', '2026-05-18 10:12:40.000', '前台虚拟支付完成', '2026-05-18 10:12:40.000', '2026-05-18 10:12:40.000'),
  (11202, 10902, 2004, 'VIRTUAL', 'PAID', 65.00, 'VP202605180002', 'virtual-payment-10902', '2026-05-18 10:28:40.000', '外带虚拟支付完成', '2026-05-18 10:28:40.000', '2026-05-18 10:28:40.000'),
  (11203, 10903, 2004, 'VIRTUAL', 'REFUNDED', 30.00, 'VP202605180003', 'virtual-payment-10903', '2026-05-18 11:05:30.000', '后续全额退款', '2026-05-18 11:05:30.000', '2026-05-18 11:20:00.000');

INSERT INTO `coffee_refund_records`
(`id`, `order_id`, `payment_record_id`, `operated_by_account_id`, `refund_no`, `status`, `refund_amount`, `reason`, `requested_at`, `processed_at`, `created_at`, `updated_at`)
VALUES
  (11301, 10903, 11203, 2004, 'RF202605180001', 'SUCCEEDED', 30.00, '顾客下错单，前台发起全额退款', '2026-05-18 11:15:00.000', '2026-05-18 11:20:00.000', '2026-05-18 11:15:00.000', '2026-05-18 11:20:00.000');

INSERT INTO `coffee_status_logs`
(`id`, `order_id`, `payment_record_id`, `refund_record_id`, `actor_account_id`, `log_type`, `from_status`, `to_status`, `note`, `payload_json`, `created_at`)
VALUES
  (11401, 10901, NULL, NULL, 2004, 'ORDER', NULL, 'WAITING_PREPARATION', '堂食下单完成', JSON_OBJECT('pickupCode', 'A021', 'tableNo', 'T01'), '2026-05-18 10:12:00.000'),
  (11402, NULL, 11201, NULL, 2004, 'PAYMENT', 'PENDING', 'PAID', '虚拟支付完成', JSON_OBJECT('amount', 67.00), '2026-05-18 10:12:40.000'),
  (11403, 10901, NULL, NULL, 2004, 'ORDER', 'WAITING_PREPARATION', 'PREPARING', '开始制作', NULL, '2026-05-18 10:14:00.000'),
  (11404, 10901, NULL, NULL, 2004, 'ORDER', 'PREPARING', 'COMPLETED', '出餐完成', NULL, '2026-05-18 10:22:00.000'),
  (11405, 10902, NULL, NULL, 2004, 'ORDER', NULL, 'WAITING_PREPARATION', '外带下单完成', JSON_OBJECT('pickupCode', 'A022'), '2026-05-18 10:28:00.000'),
  (11406, NULL, 11202, NULL, 2004, 'PAYMENT', 'PENDING', 'PAID', '虚拟支付完成', JSON_OBJECT('amount', 65.00), '2026-05-18 10:28:40.000'),
  (11407, 10902, NULL, NULL, 2004, 'ORDER', 'WAITING_PREPARATION', 'PREPARING', '制作中', NULL, '2026-05-18 10:30:00.000'),
  (11408, 10903, NULL, NULL, 2004, 'ORDER', NULL, 'WAITING_PREPARATION', '堂食下单完成', JSON_OBJECT('pickupCode', 'A023', 'tableNo', 'T03'), '2026-05-18 11:05:00.000'),
  (11409, NULL, 11203, NULL, 2004, 'PAYMENT', 'PENDING', 'PAID', '虚拟支付完成', JSON_OBJECT('amount', 30.00), '2026-05-18 11:05:30.000'),
  (11410, NULL, NULL, 11301, 2004, 'REFUND', 'PENDING', 'SUCCEEDED', '前台完成退款', JSON_OBJECT('refundAmount', 30.00), '2026-05-18 11:20:00.000'),
  (11411, 10903, NULL, NULL, 2004, 'ORDER', 'WAITING_PREPARATION', 'REFUNDED', '订单已全额退款关闭', JSON_OBJECT('refundNo', 'RF202605180001'), '2026-05-18 11:20:00.000');
