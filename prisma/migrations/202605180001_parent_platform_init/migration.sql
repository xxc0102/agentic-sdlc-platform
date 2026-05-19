CREATE TABLE `media_assets` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `object_key` VARCHAR(255) NOT NULL,
  `bucket` VARCHAR(80) NOT NULL,
  `file_name` VARCHAR(255) NOT NULL,
  `mime_type` VARCHAR(120) NOT NULL,
  `file_size` INT UNSIGNED NOT NULL,
  `checksum_sha256` CHAR(64) NULL,
  `purpose` ENUM('AVATAR', 'POST', 'TASK_PROOF', 'KNOWLEDGE', 'REWARD', 'ICON', 'OTHER') NOT NULL DEFAULT 'OTHER',
  `width` INT UNSIGNED NULL,
  `height` INT UNSIGNED NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_media_assets_object_key` (`object_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `accounts` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `username` VARCHAR(40) NOT NULL,
  `display_name` VARCHAR(80) NOT NULL,
  `password_hash` VARCHAR(255) NULL,
  `phone` VARCHAR(20) NULL,
  `email` VARCHAR(120) NULL,
  `wechat_open_id` VARCHAR(64) NULL,
  `wechat_union_id` VARCHAR(64) NULL,
  `avatar_asset_id` BIGINT UNSIGNED NULL,
  `status` ENUM('ACTIVE', 'PENDING_VERIFICATION', 'SUSPENDED', 'DISABLED') NOT NULL DEFAULT 'ACTIVE',
  `is_phone_verified` TINYINT(1) NOT NULL DEFAULT 0,
  `last_login_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_accounts_username` (`username`),
  UNIQUE KEY `uk_accounts_phone` (`phone`),
  UNIQUE KEY `uk_accounts_email` (`email`),
  UNIQUE KEY `uk_accounts_wechat_open_id` (`wechat_open_id`),
  UNIQUE KEY `uk_accounts_wechat_union_id` (`wechat_union_id`),
  KEY `idx_accounts_status_created_at` (`status`, `created_at`),
  CONSTRAINT `fk_accounts_avatar_asset` FOREIGN KEY (`avatar_asset_id`) REFERENCES `media_assets` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `account_roles` (
  `account_id` BIGINT UNSIGNED NOT NULL,
  `role` ENUM('PARENT', 'TEACHER', 'ADMIN', 'STUDENT') NOT NULL,
  `granted_by_account_id` BIGINT UNSIGNED NULL,
  `granted_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `is_primary` TINYINT(1) NOT NULL DEFAULT 0,
  PRIMARY KEY (`account_id`, `role`),
  KEY `idx_account_roles_role_granted_at` (`role`, `granted_at`),
  CONSTRAINT `fk_account_roles_account` FOREIGN KEY (`account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `fk_account_roles_granted_by` FOREIGN KEY (`granted_by_account_id`) REFERENCES `accounts` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `parent_profiles` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `account_id` BIGINT UNSIGNED NOT NULL,
  `relation_label` VARCHAR(30) NULL,
  `default_relation` ENUM('FATHER', 'MOTHER', 'GRANDFATHER', 'GRANDMOTHER', 'GUARDIAN', 'OTHER') NULL,
  `remark` VARCHAR(255) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_parent_profiles_account_id` (`account_id`),
  CONSTRAINT `fk_parent_profiles_account` FOREIGN KEY (`account_id`) REFERENCES `accounts` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `teacher_profiles` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `account_id` BIGINT UNSIGNED NOT NULL,
  `teacher_no` VARCHAR(40) NOT NULL,
  `real_name` VARCHAR(80) NOT NULL,
  `mobile` VARCHAR(20) NULL,
  `title` VARCHAR(80) NULL,
  `subject_name` VARCHAR(80) NULL,
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_teacher_profiles_account_id` (`account_id`),
  UNIQUE KEY `uk_teacher_profiles_teacher_no` (`teacher_no`),
  KEY `idx_teacher_profiles_active_real_name` (`is_active`, `real_name`),
  CONSTRAINT `fk_teacher_profiles_account` FOREIGN KEY (`account_id`) REFERENCES `accounts` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `schools` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `code` VARCHAR(50) NOT NULL,
  `name` VARCHAR(120) NOT NULL,
  `city_name` VARCHAR(80) NULL,
  `district_name` VARCHAR(80) NULL,
  `address` VARCHAR(255) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_schools_code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `grade_levels` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `code` VARCHAR(50) NOT NULL,
  `name` VARCHAR(80) NOT NULL,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_grade_levels_code` (`code`),
  KEY `idx_grade_levels_sort_order_id` (`sort_order`, `id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `classrooms` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `school_id` BIGINT UNSIGNED NOT NULL,
  `grade_level_id` BIGINT UNSIGNED NOT NULL,
  `code` VARCHAR(50) NOT NULL,
  `name` VARCHAR(80) NOT NULL,
  `enrollment_year` SMALLINT UNSIGNED NOT NULL,
  `is_graduated` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_classrooms_school_id_code` (`school_id`, `code`),
  KEY `idx_classrooms_school_grade_name` (`school_id`, `grade_level_id`, `name`),
  CONSTRAINT `fk_classrooms_school` FOREIGN KEY (`school_id`) REFERENCES `schools` (`id`),
  CONSTRAINT `fk_classrooms_grade_level` FOREIGN KEY (`grade_level_id`) REFERENCES `grade_levels` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `students` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `school_id` BIGINT UNSIGNED NULL,
  `current_grade_level_id` BIGINT UNSIGNED NULL,
  `student_no` VARCHAR(40) NOT NULL,
  `real_name` VARCHAR(80) NOT NULL,
  `gender` ENUM('UNKNOWN', 'MALE', 'FEMALE') NOT NULL DEFAULT 'UNKNOWN',
  `birthday` DATE NULL,
  `avatar_asset_id` BIGINT UNSIGNED NULL,
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_students_school_id_student_no` (`school_id`, `student_no`),
  KEY `idx_students_real_name_active` (`real_name`, `is_active`),
  CONSTRAINT `fk_students_school` FOREIGN KEY (`school_id`) REFERENCES `schools` (`id`),
  CONSTRAINT `fk_students_grade_level` FOREIGN KEY (`current_grade_level_id`) REFERENCES `grade_levels` (`id`),
  CONSTRAINT `fk_students_avatar_asset` FOREIGN KEY (`avatar_asset_id`) REFERENCES `media_assets` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `parent_child_bindings` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `parent_account_id` BIGINT UNSIGNED NOT NULL,
  `student_id` BIGINT UNSIGNED NOT NULL,
  `relation` ENUM('FATHER', 'MOTHER', 'GRANDFATHER', 'GRANDMOTHER', 'GUARDIAN', 'OTHER') NOT NULL,
  `is_default` TINYINT(1) NOT NULL DEFAULT 0,
  `status` ENUM('PENDING', 'ACTIVE', 'UNBOUND', 'REJECTED') NOT NULL DEFAULT 'ACTIVE',
  `bound_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `unbound_at` DATETIME(3) NULL,
  `note` VARCHAR(255) NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_parent_child_bindings_parent_student` (`parent_account_id`, `student_id`),
  KEY `idx_parent_child_bindings_student_status` (`student_id`, `status`),
  KEY `idx_parent_child_bindings_parent_status_default` (`parent_account_id`, `status`, `is_default`),
  CONSTRAINT `fk_parent_child_bindings_parent` FOREIGN KEY (`parent_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `fk_parent_child_bindings_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `class_students` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `class_id` BIGINT UNSIGNED NOT NULL,
  `student_id` BIGINT UNSIGNED NOT NULL,
  `seat_no` SMALLINT UNSIGNED NULL,
  `joined_at` DATETIME(3) NOT NULL,
  `left_at` DATETIME(3) NULL,
  `status` ENUM('ACTIVE', 'LEFT', 'GRADUATED') NOT NULL DEFAULT 'ACTIVE',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_class_students_class_student_joined_at` (`class_id`, `student_id`, `joined_at`),
  KEY `idx_class_students_student_status` (`student_id`, `status`),
  KEY `idx_class_students_class_status_seat_no` (`class_id`, `status`, `seat_no`),
  CONSTRAINT `fk_class_students_class` FOREIGN KEY (`class_id`) REFERENCES `classrooms` (`id`),
  CONSTRAINT `fk_class_students_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `class_teachers` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `class_id` BIGINT UNSIGNED NOT NULL,
  `teacher_profile_id` BIGINT UNSIGNED NOT NULL,
  `role` ENUM('HEADTEACHER', 'SUBJECT_TEACHER', 'ASSISTANT') NOT NULL,
  `subject_name` VARCHAR(80) NULL,
  `started_at` DATETIME(3) NOT NULL,
  `ended_at` DATETIME(3) NULL,
  PRIMARY KEY (`id`),
  KEY `idx_class_teachers_class_role_ended_at` (`class_id`, `role`, `ended_at`),
  KEY `idx_class_teachers_teacher_ended_at` (`teacher_profile_id`, `ended_at`),
  CONSTRAINT `fk_class_teachers_class` FOREIGN KEY (`class_id`) REFERENCES `classrooms` (`id`),
  CONSTRAINT `fk_class_teachers_teacher_profile` FOREIGN KEY (`teacher_profile_id`) REFERENCES `teacher_profiles` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `seasons` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `code` VARCHAR(50) NOT NULL,
  `name` VARCHAR(120) NOT NULL,
  `description` TEXT NULL,
  `status` ENUM('DRAFT', 'PUBLISHED', 'ACTIVE', 'FINISHED', 'ARCHIVED') NOT NULL DEFAULT 'DRAFT',
  `starts_at` DATETIME(3) NOT NULL,
  `ends_at` DATETIME(3) NOT NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_seasons_code` (`code`),
  KEY `idx_seasons_status_starts_at` (`status`, `starts_at`),
  CONSTRAINT `ck_seasons_time_range` CHECK (`starts_at` < `ends_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `student_seasons` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `student_id` BIGINT UNSIGNED NOT NULL,
  `season_id` BIGINT UNSIGNED NOT NULL,
  `class_id` BIGINT UNSIGNED NULL,
  `current_star_balance` INT UNSIGNED NOT NULL DEFAULT 0,
  `current_lottery_ticket_balance` INT UNSIGNED NOT NULL DEFAULT 0,
  `current_growth_value_balance` INT UNSIGNED NOT NULL DEFAULT 0,
  `current_rank_score` INT UNSIGNED NOT NULL DEFAULT 0,
  `task_assigned_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `task_approved_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `task_rejected_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `pending_review_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `last_settled_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_student_seasons_student_season` (`student_id`, `season_id`),
  KEY `idx_student_seasons_season_class_rank_score` (`season_id`, `class_id`, `current_rank_score`),
  KEY `idx_student_seasons_season_star_balance` (`season_id`, `current_star_balance`),
  CONSTRAINT `fk_student_seasons_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`),
  CONSTRAINT `fk_student_seasons_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`),
  CONSTRAINT `fk_student_seasons_class` FOREIGN KEY (`class_id`) REFERENCES `classrooms` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `task_templates` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `season_id` BIGINT UNSIGNED NULL,
  `created_by_account_id` BIGINT UNSIGNED NULL,
  `title` VARCHAR(120) NOT NULL,
  `description` TEXT NULL,
  `default_reward_star` INT UNSIGNED NOT NULL DEFAULT 0,
  `default_reward_growth` INT UNSIGNED NOT NULL DEFAULT 0,
  `default_reward_ticket` INT UNSIGNED NOT NULL DEFAULT 0,
  `default_reward_rank_score` INT UNSIGNED NOT NULL DEFAULT 0,
  `is_enabled` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  KEY `idx_task_templates_season_enabled_id` (`season_id`, `is_enabled`, `id`),
  CONSTRAINT `fk_task_templates_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`),
  CONSTRAINT `fk_task_templates_created_by` FOREIGN KEY (`created_by_account_id`) REFERENCES `accounts` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `task_assignments` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `task_template_id` BIGINT UNSIGNED NULL,
  `season_id` BIGINT UNSIGNED NOT NULL,
  `class_id` BIGINT UNSIGNED NULL,
  `student_id` BIGINT UNSIGNED NULL,
  `created_by_account_id` BIGINT UNSIGNED NOT NULL,
  `source` ENUM('SCHOOL', 'FAMILY') NOT NULL,
  `scope` ENUM('CLASS', 'STUDENT') NOT NULL,
  `title` VARCHAR(120) NOT NULL,
  `description` TEXT NULL,
  `requires_proof` TINYINT(1) NOT NULL DEFAULT 1,
  `reward_star` INT UNSIGNED NOT NULL DEFAULT 0,
  `reward_growth_value` INT UNSIGNED NOT NULL DEFAULT 0,
  `reward_lottery_ticket` INT UNSIGNED NOT NULL DEFAULT 0,
  `reward_rank_score` INT UNSIGNED NOT NULL DEFAULT 0,
  `starts_at` DATETIME(3) NULL,
  `due_at` DATETIME(3) NULL,
  `status` ENUM('DRAFT', 'PUBLISHED', 'CLOSED', 'CANCELLED') NOT NULL DEFAULT 'PUBLISHED',
  `published_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `closed_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  KEY `idx_task_assignments_season_class_status_due_at` (`season_id`, `class_id`, `status`, `due_at`, `id`),
  KEY `idx_task_assignments_student_status_published_at` (`student_id`, `status`, `published_at`, `id`),
  KEY `idx_task_assignments_source_status_published_at` (`source`, `status`, `published_at`, `id`),
  CONSTRAINT `fk_task_assignments_template` FOREIGN KEY (`task_template_id`) REFERENCES `task_templates` (`id`),
  CONSTRAINT `fk_task_assignments_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`),
  CONSTRAINT `fk_task_assignments_class` FOREIGN KEY (`class_id`) REFERENCES `classrooms` (`id`),
  CONSTRAINT `fk_task_assignments_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`),
  CONSTRAINT `fk_task_assignments_created_by` FOREIGN KEY (`created_by_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `ck_task_assignments_scope_target` CHECK (
    (`scope` = 'CLASS' AND `class_id` IS NOT NULL AND `student_id` IS NULL)
    OR (`scope` = 'STUDENT' AND `student_id` IS NOT NULL)
  ),
  CONSTRAINT `ck_task_assignments_family_single_student` CHECK (
    (`source` <> 'FAMILY')
    OR (`source` = 'FAMILY' AND `scope` = 'STUDENT' AND `student_id` IS NOT NULL)
  ),
  CONSTRAINT `ck_task_assignments_due_at_after_start` CHECK (
    `due_at` IS NULL OR `starts_at` IS NULL OR `starts_at` <= `due_at`
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `task_submissions` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `task_assignment_id` BIGINT UNSIGNED NOT NULL,
  `season_id` BIGINT UNSIGNED NOT NULL,
  `student_id` BIGINT UNSIGNED NOT NULL,
  `submitted_by_account_id` BIGINT UNSIGNED NULL,
  `attempt_no` SMALLINT UNSIGNED NOT NULL DEFAULT 1,
  `proof_text` TEXT NULL,
  `proof_json` JSON NULL,
  `status` ENUM('PENDING_REVIEW', 'APPROVED', 'REJECTED', 'REVOKED') NOT NULL DEFAULT 'PENDING_REVIEW',
  `rejection_reason` VARCHAR(255) NULL,
  `submitted_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `reviewed_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_task_submissions_assignment_attempt_no` (`task_assignment_id`, `attempt_no`),
  KEY `idx_task_submissions_student_status_submitted_at` (`student_id`, `status`, `submitted_at`, `id`),
  KEY `idx_task_submissions_assignment_status_submitted_at` (`task_assignment_id`, `status`, `submitted_at`),
  CONSTRAINT `fk_task_submissions_assignment` FOREIGN KEY (`task_assignment_id`) REFERENCES `task_assignments` (`id`),
  CONSTRAINT `fk_task_submissions_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`),
  CONSTRAINT `fk_task_submissions_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`),
  CONSTRAINT `fk_task_submissions_submitted_by` FOREIGN KEY (`submitted_by_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `ck_task_submissions_review_state` CHECK (
    (`status` = 'PENDING_REVIEW' AND `reviewed_at` IS NULL)
    OR (`status` IN ('APPROVED', 'REJECTED', 'REVOKED') AND `reviewed_at` IS NOT NULL)
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `task_submission_assets` (
  `submission_id` BIGINT UNSIGNED NOT NULL,
  `asset_id` BIGINT UNSIGNED NOT NULL,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (`submission_id`, `asset_id`),
  KEY `idx_task_submission_assets_asset_id` (`asset_id`),
  CONSTRAINT `fk_task_submission_assets_submission` FOREIGN KEY (`submission_id`) REFERENCES `task_submissions` (`id`),
  CONSTRAINT `fk_task_submission_assets_asset` FOREIGN KEY (`asset_id`) REFERENCES `media_assets` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `reward_items` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `code` VARCHAR(50) NOT NULL,
  `season_id` BIGINT UNSIGNED NULL,
  `scope_class_id` BIGINT UNSIGNED NULL,
  `cover_asset_id` BIGINT UNSIGNED NULL,
  `reward_type` ENUM('VIRTUAL', 'PHYSICAL', 'FAMILY_PROMISE') NOT NULL,
  `title` VARCHAR(120) NOT NULL,
  `description` TEXT NULL,
  `status` ENUM('DRAFT', 'ACTIVE', 'OFFLINE') NOT NULL DEFAULT 'DRAFT',
  `price_star` INT UNSIGNED NOT NULL DEFAULT 0,
  `price_lottery_ticket` INT UNSIGNED NOT NULL DEFAULT 0,
  `price_growth_value` INT UNSIGNED NOT NULL DEFAULT 0,
  `stock_total` INT UNSIGNED NULL,
  `stock_locked` INT UNSIGNED NOT NULL DEFAULT 0,
  `stock_used` INT UNSIGNED NOT NULL DEFAULT 0,
  `per_child_limit` INT UNSIGNED NULL,
  `requires_shipping` TINYINT(1) NOT NULL DEFAULT 0,
  `requires_promise_note` TINYINT(1) NOT NULL DEFAULT 0,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `published_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_reward_items_code` (`code`),
  KEY `idx_reward_items_season_status_sort_order` (`season_id`, `status`, `sort_order`, `id`),
  KEY `idx_reward_items_type_status_published_at` (`reward_type`, `status`, `published_at`),
  CONSTRAINT `fk_reward_items_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`),
  CONSTRAINT `fk_reward_items_scope_class` FOREIGN KEY (`scope_class_id`) REFERENCES `classrooms` (`id`),
  CONSTRAINT `fk_reward_items_cover_asset` FOREIGN KEY (`cover_asset_id`) REFERENCES `media_assets` (`id`),
  CONSTRAINT `ck_reward_items_price_positive` CHECK (
    `price_star` + `price_lottery_ticket` + `price_growth_value` > 0
  ),
  CONSTRAINT `ck_reward_items_shipping_type` CHECK (
    (`requires_shipping` = 0 OR `reward_type` = 'PHYSICAL')
  ),
  CONSTRAINT `ck_reward_items_promise_type` CHECK (
    (`requires_promise_note` = 0 OR `reward_type` = 'FAMILY_PROMISE')
  ),
  CONSTRAINT `ck_reward_items_stock_usage` CHECK (
    `stock_total` IS NULL OR (`stock_total` >= `stock_locked` AND `stock_total` >= `stock_used`)
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `reward_orders` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `order_no` VARCHAR(40) NOT NULL,
  `reward_item_id` BIGINT UNSIGNED NOT NULL,
  `student_id` BIGINT UNSIGNED NOT NULL,
  `season_id` BIGINT UNSIGNED NULL,
  `parent_account_id` BIGINT UNSIGNED NOT NULL,
  `reward_type_snapshot` ENUM('VIRTUAL', 'PHYSICAL', 'FAMILY_PROMISE') NOT NULL,
  `reward_title_snapshot` VARCHAR(120) NOT NULL,
  `price_star_snapshot` INT UNSIGNED NOT NULL DEFAULT 0,
  `price_lottery_ticket_snapshot` INT UNSIGNED NOT NULL DEFAULT 0,
  `price_growth_value_snapshot` INT UNSIGNED NOT NULL DEFAULT 0,
  `status` ENUM('PENDING', 'APPROVED', 'REJECTED', 'FULFILLING', 'SHIPPED', 'COMPLETED', 'CANCELLED') NOT NULL DEFAULT 'PENDING',
  `fulfillment_status` ENUM('NONE', 'WAITING', 'PROCESSING', 'SHIPPED', 'DELIVERED', 'CONFIRMED') NOT NULL DEFAULT 'NONE',
  `promise_note` VARCHAR(255) NULL,
  `shipping_address_json` JSON NULL,
  `remark` VARCHAR(255) NULL,
  `idempotency_key` VARCHAR(80) NOT NULL,
  `approved_at` DATETIME(3) NULL,
  `rejected_at` DATETIME(3) NULL,
  `fulfilled_at` DATETIME(3) NULL,
  `completed_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_reward_orders_order_no` (`order_no`),
  UNIQUE KEY `uk_reward_orders_idempotency_key` (`idempotency_key`),
  KEY `idx_reward_orders_parent_status_created_at` (`parent_account_id`, `status`, `created_at`, `id`),
  KEY `idx_reward_orders_student_status_created_at` (`student_id`, `status`, `created_at`, `id`),
  KEY `idx_reward_orders_item_status_created_at` (`reward_item_id`, `status`, `created_at`),
  CONSTRAINT `fk_reward_orders_reward_item` FOREIGN KEY (`reward_item_id`) REFERENCES `reward_items` (`id`),
  CONSTRAINT `fk_reward_orders_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`),
  CONSTRAINT `fk_reward_orders_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`),
  CONSTRAINT `fk_reward_orders_parent_account` FOREIGN KEY (`parent_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `ck_reward_orders_price_positive` CHECK (
    `price_star_snapshot` + `price_lottery_ticket_snapshot` + `price_growth_value_snapshot` > 0
  ),
  CONSTRAINT `ck_reward_orders_shipping_payload` CHECK (
    (`reward_type_snapshot` <> 'PHYSICAL') OR (`shipping_address_json` IS NOT NULL)
  ),
  CONSTRAINT `ck_reward_orders_promise_payload` CHECK (
    (`reward_type_snapshot` <> 'FAMILY_PROMISE') OR (`promise_note` IS NOT NULL)
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `approval_tickets` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `ticket_no` VARCHAR(40) NOT NULL,
  `ticket_type` ENUM('TASK_SUBMISSION', 'REWARD_ORDER') NOT NULL,
  `task_submission_id` BIGINT UNSIGNED NULL,
  `reward_order_id` BIGINT UNSIGNED NULL,
  `student_id` BIGINT UNSIGNED NOT NULL,
  `parent_account_id` BIGINT UNSIGNED NOT NULL,
  `status` ENUM('PENDING', 'APPROVED', 'REJECTED', 'REVOKED', 'CANCELLED') NOT NULL DEFAULT 'PENDING',
  `current_step` VARCHAR(40) NOT NULL DEFAULT 'parent_review',
  `submitted_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `decided_at` DATETIME(3) NULL,
  `decided_by_account_id` BIGINT UNSIGNED NULL,
  `decision_note` VARCHAR(255) NULL,
  `snapshot_json` JSON NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_approval_tickets_ticket_no` (`ticket_no`),
  UNIQUE KEY `uk_approval_tickets_task_submission_id` (`task_submission_id`),
  UNIQUE KEY `uk_approval_tickets_reward_order_id` (`reward_order_id`),
  KEY `idx_approval_tickets_parent_status_submitted_at` (`parent_account_id`, `status`, `submitted_at`, `id`),
  KEY `idx_approval_tickets_type_status_submitted_at` (`ticket_type`, `status`, `submitted_at`, `id`),
  CONSTRAINT `fk_approval_tickets_task_submission` FOREIGN KEY (`task_submission_id`) REFERENCES `task_submissions` (`id`),
  CONSTRAINT `fk_approval_tickets_reward_order` FOREIGN KEY (`reward_order_id`) REFERENCES `reward_orders` (`id`),
  CONSTRAINT `fk_approval_tickets_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`),
  CONSTRAINT `fk_approval_tickets_parent_account` FOREIGN KEY (`parent_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `fk_approval_tickets_decided_by` FOREIGN KEY (`decided_by_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `ck_approval_tickets_target_exactly_one` CHECK (
    ((`task_submission_id` IS NOT NULL) + (`reward_order_id` IS NOT NULL)) = 1
  ),
  CONSTRAINT `ck_approval_tickets_type_target_match` CHECK (
    (`ticket_type` = 'TASK_SUBMISSION' AND `task_submission_id` IS NOT NULL AND `reward_order_id` IS NULL)
    OR (`ticket_type` = 'REWARD_ORDER' AND `reward_order_id` IS NOT NULL AND `task_submission_id` IS NULL)
  ),
  CONSTRAINT `ck_approval_tickets_decision_state` CHECK (
    (`status` = 'PENDING' AND `decided_at` IS NULL AND `decided_by_account_id` IS NULL)
    OR (`status` IN ('APPROVED', 'REJECTED', 'REVOKED') AND `decided_at` IS NOT NULL AND `decided_by_account_id` IS NOT NULL)
    OR (`status` = 'CANCELLED')
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `approval_action_logs` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `ticket_id` BIGINT UNSIGNED NOT NULL,
  `actor_account_id` BIGINT UNSIGNED NOT NULL,
  `action` ENUM('SUBMITTED', 'APPROVED', 'REJECTED', 'REVOKED', 'RESUBMITTED', 'COMMENTED') NOT NULL,
  `from_status` ENUM('PENDING', 'APPROVED', 'REJECTED', 'REVOKED', 'CANCELLED') NULL,
  `to_status` ENUM('PENDING', 'APPROVED', 'REJECTED', 'REVOKED', 'CANCELLED') NOT NULL,
  `note` VARCHAR(255) NULL,
  `snapshot_json` JSON NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  KEY `idx_approval_action_logs_ticket_created_at` (`ticket_id`, `created_at`),
  KEY `idx_approval_action_logs_actor_created_at` (`actor_account_id`, `created_at`),
  CONSTRAINT `fk_approval_action_logs_ticket` FOREIGN KEY (`ticket_id`) REFERENCES `approval_tickets` (`id`),
  CONSTRAINT `fk_approval_action_logs_actor` FOREIGN KEY (`actor_account_id`) REFERENCES `accounts` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `growth_settlements` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `settlement_no` VARCHAR(40) NOT NULL,
  `approval_ticket_id` BIGINT UNSIGNED NULL,
  `student_season_id` BIGINT UNSIGNED NOT NULL,
  `student_id` BIGINT UNSIGNED NOT NULL,
  `season_id` BIGINT UNSIGNED NOT NULL,
  `source_type` ENUM('TASK_APPROVAL', 'REWARD_REDEEM', 'MANUAL_ADJUST', 'ROLLBACK', 'SEASON_INIT') NOT NULL,
  `source_id` BIGINT UNSIGNED NULL,
  `status` ENUM('APPLIED', 'ROLLED_BACK') NOT NULL DEFAULT 'APPLIED',
  `total_star_delta` INT NOT NULL DEFAULT 0,
  `total_lottery_ticket_delta` INT NOT NULL DEFAULT 0,
  `total_growth_value_delta` INT NOT NULL DEFAULT 0,
  `total_rank_score_delta` INT NOT NULL DEFAULT 0,
  `rollback_of_settlement_id` BIGINT UNSIGNED NULL,
  `idempotency_key` VARCHAR(80) NOT NULL,
  `applied_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `rolled_back_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_growth_settlements_settlement_no` (`settlement_no`),
  UNIQUE KEY `uk_growth_settlements_approval_ticket_id` (`approval_ticket_id`),
  UNIQUE KEY `uk_growth_settlements_rollback_of_settlement_id` (`rollback_of_settlement_id`),
  UNIQUE KEY `uk_growth_settlements_idempotency_key` (`idempotency_key`),
  KEY `idx_growth_settlements_student_season_applied_at` (`student_id`, `season_id`, `applied_at`, `id`),
  KEY `idx_growth_settlements_source_type_source_id` (`source_type`, `source_id`),
  CONSTRAINT `fk_growth_settlements_approval_ticket` FOREIGN KEY (`approval_ticket_id`) REFERENCES `approval_tickets` (`id`),
  CONSTRAINT `fk_growth_settlements_student_season` FOREIGN KEY (`student_season_id`) REFERENCES `student_seasons` (`id`),
  CONSTRAINT `fk_growth_settlements_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`),
  CONSTRAINT `fk_growth_settlements_rollback_of` FOREIGN KEY (`rollback_of_settlement_id`) REFERENCES `growth_settlements` (`id`),
  CONSTRAINT `ck_growth_settlements_rollback_semantics` CHECK (
    (`source_type` <> 'ROLLBACK' AND `rollback_of_settlement_id` IS NULL)
    OR (`source_type` = 'ROLLBACK' AND `rollback_of_settlement_id` IS NOT NULL)
  ),
  CONSTRAINT `ck_growth_settlements_non_zero_delta` CHECK (
    `total_star_delta` <> 0
    OR `total_lottery_ticket_delta` <> 0
    OR `total_growth_value_delta` <> 0
    OR `total_rank_score_delta` <> 0
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `growth_ledger_entries` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `student_season_id` BIGINT UNSIGNED NOT NULL,
  `settlement_id` BIGINT UNSIGNED NOT NULL,
  `student_id` BIGINT UNSIGNED NOT NULL,
  `season_id` BIGINT UNSIGNED NOT NULL,
  `asset_type` ENUM('STAR', 'LOTTERY_TICKET', 'GROWTH_VALUE', 'RANK_SCORE') NOT NULL,
  `delta_value` INT NOT NULL,
  `balance_before` INT UNSIGNED NOT NULL,
  `balance_after` INT UNSIGNED NOT NULL,
  `source_type` ENUM('TASK_APPROVAL', 'REWARD_REDEEM', 'MANUAL_ADJUST', 'ROLLBACK', 'SEASON_INIT') NOT NULL,
  `source_id` BIGINT UNSIGNED NULL,
  `idempotency_key` VARCHAR(80) NOT NULL,
  `occurred_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_growth_ledger_entries_idempotency_key` (`idempotency_key`),
  KEY `idx_growth_ledger_entries_student_season_occurred_at` (`student_season_id`, `occurred_at`, `id`),
  KEY `idx_growth_ledger_entries_settlement_asset_type` (`settlement_id`, `asset_type`),
  KEY `idx_growth_ledger_entries_season_student_asset_occurred` (`season_id`, `student_id`, `asset_type`, `occurred_at`),
  CONSTRAINT `fk_growth_ledger_entries_student_season` FOREIGN KEY (`student_season_id`) REFERENCES `student_seasons` (`id`),
  CONSTRAINT `fk_growth_ledger_entries_settlement` FOREIGN KEY (`settlement_id`) REFERENCES `growth_settlements` (`id`),
  CONSTRAINT `ck_growth_ledger_entries_balance_non_negative` CHECK (
    `balance_after` >= 0
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `leaderboard_snapshots` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `season_id` BIGINT UNSIGNED NOT NULL,
  `class_id` BIGINT UNSIGNED NOT NULL,
  `board_type` ENUM('CLASS_SEASON_STAR', 'CLASS_SEASON_GROWTH', 'CLASS_SEASON_RANK_SCORE') NOT NULL,
  `period_key` VARCHAR(40) NOT NULL,
  `version` SMALLINT UNSIGNED NOT NULL DEFAULT 1,
  `status` ENUM('BUILDING', 'READY', 'FAILED') NOT NULL DEFAULT 'BUILDING',
  `total_participants` INT UNSIGNED NOT NULL DEFAULT 0,
  `snapshot_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_leaderboard_snapshots_scope_version` (`season_id`, `class_id`, `board_type`, `period_key`, `version`),
  KEY `idx_leaderboard_snapshots_class_type_status_snapshot` (`class_id`, `board_type`, `status`, `snapshot_at`),
  CONSTRAINT `fk_leaderboard_snapshots_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`),
  CONSTRAINT `fk_leaderboard_snapshots_class` FOREIGN KEY (`class_id`) REFERENCES `classrooms` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `leaderboard_snapshot_entries` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `snapshot_id` BIGINT UNSIGNED NOT NULL,
  `student_season_id` BIGINT UNSIGNED NOT NULL,
  `class_id` BIGINT UNSIGNED NOT NULL,
  `student_id` BIGINT UNSIGNED NOT NULL,
  `rank_position` INT UNSIGNED NOT NULL,
  `score_value` INT UNSIGNED NOT NULL,
  `star_balance` INT UNSIGNED NOT NULL,
  `growth_value` INT UNSIGNED NOT NULL,
  `lottery_ticket` INT UNSIGNED NOT NULL,
  `rank_score` INT UNSIGNED NOT NULL,
  `delta_rank` INT NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_leaderboard_snapshot_entries_snapshot_student` (`snapshot_id`, `student_id`),
  UNIQUE KEY `uk_leaderboard_snapshot_entries_snapshot_rank_position` (`snapshot_id`, `rank_position`),
  KEY `idx_leaderboard_snapshot_entries_snapshot_rank` (`snapshot_id`, `rank_position`),
  KEY `idx_leaderboard_snapshot_entries_class_rank` (`class_id`, `rank_position`),
  CONSTRAINT `fk_leaderboard_snapshot_entries_snapshot` FOREIGN KEY (`snapshot_id`) REFERENCES `leaderboard_snapshots` (`id`),
  CONSTRAINT `fk_leaderboard_snapshot_entries_student_season` FOREIGN KEY (`student_season_id`) REFERENCES `student_seasons` (`id`),
  CONSTRAINT `fk_leaderboard_snapshot_entries_class` FOREIGN KEY (`class_id`) REFERENCES `classrooms` (`id`),
  CONSTRAINT `fk_leaderboard_snapshot_entries_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `feed_posts` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `class_id` BIGINT UNSIGNED NOT NULL,
  `season_id` BIGINT UNSIGNED NULL,
  `author_account_id` BIGINT UNSIGNED NOT NULL,
  `author_student_id` BIGINT UNSIGNED NULL,
  `post_type` ENUM('CLASS_DYNAMIC', 'HOMEWORK_SHOWCASE', 'HONOR_MOMENT', 'NOTICE') NOT NULL,
  `visibility` ENUM('CLASS_ONLY') NOT NULL DEFAULT 'CLASS_ONLY',
  `moderation_status` ENUM('NONE', 'PENDING', 'APPROVED', 'REJECTED', 'HIDDEN') NOT NULL DEFAULT 'APPROVED',
  `title` VARCHAR(120) NULL,
  `content` TEXT NOT NULL,
  `like_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `comment_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `last_interacted_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `is_pinned` TINYINT(1) NOT NULL DEFAULT 0,
  `published_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `deleted_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  KEY `idx_feed_posts_class_status_published_at` (`class_id`, `moderation_status`, `published_at`, `id`),
  KEY `idx_feed_posts_class_pinned_last_interacted` (`class_id`, `is_pinned`, `last_interacted_at`, `id`),
  KEY `idx_feed_posts_author_published_at` (`author_account_id`, `published_at`),
  CONSTRAINT `fk_feed_posts_class` FOREIGN KEY (`class_id`) REFERENCES `classrooms` (`id`),
  CONSTRAINT `fk_feed_posts_season` FOREIGN KEY (`season_id`) REFERENCES `seasons` (`id`),
  CONSTRAINT `fk_feed_posts_author_account` FOREIGN KEY (`author_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `fk_feed_posts_author_student` FOREIGN KEY (`author_student_id`) REFERENCES `students` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `feed_post_assets` (
  `post_id` BIGINT UNSIGNED NOT NULL,
  `asset_id` BIGINT UNSIGNED NOT NULL,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (`post_id`, `asset_id`),
  KEY `idx_feed_post_assets_asset_id` (`asset_id`),
  CONSTRAINT `fk_feed_post_assets_post` FOREIGN KEY (`post_id`) REFERENCES `feed_posts` (`id`),
  CONSTRAINT `fk_feed_post_assets_asset` FOREIGN KEY (`asset_id`) REFERENCES `media_assets` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `feed_comments` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `post_id` BIGINT UNSIGNED NOT NULL,
  `class_id` BIGINT UNSIGNED NOT NULL,
  `parent_comment_id` BIGINT UNSIGNED NULL,
  `root_comment_id` BIGINT UNSIGNED NULL,
  `author_account_id` BIGINT UNSIGNED NOT NULL,
  `author_student_id` BIGINT UNSIGNED NULL,
  `moderation_status` ENUM('NONE', 'PENDING', 'APPROVED', 'REJECTED', 'HIDDEN') NOT NULL DEFAULT 'APPROVED',
  `content` TEXT NOT NULL,
  `like_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `reply_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `deleted_at` DATETIME(3) NULL,
  PRIMARY KEY (`id`),
  KEY `idx_feed_comments_post_status_created_at` (`post_id`, `moderation_status`, `created_at`, `id`),
  KEY `idx_feed_comments_parent_created_at` (`parent_comment_id`, `created_at`),
  KEY `idx_feed_comments_author_created_at` (`author_account_id`, `created_at`),
  CONSTRAINT `fk_feed_comments_post` FOREIGN KEY (`post_id`) REFERENCES `feed_posts` (`id`),
  CONSTRAINT `fk_feed_comments_class` FOREIGN KEY (`class_id`) REFERENCES `classrooms` (`id`),
  CONSTRAINT `fk_feed_comments_parent` FOREIGN KEY (`parent_comment_id`) REFERENCES `feed_comments` (`id`),
  CONSTRAINT `fk_feed_comments_root` FOREIGN KEY (`root_comment_id`) REFERENCES `feed_comments` (`id`),
  CONSTRAINT `fk_feed_comments_author_account` FOREIGN KEY (`author_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `fk_feed_comments_author_student` FOREIGN KEY (`author_student_id`) REFERENCES `students` (`id`),
  CONSTRAINT `ck_feed_comments_root_parent_consistent` CHECK (
    (`parent_comment_id` IS NULL AND `root_comment_id` IS NULL)
    OR (`parent_comment_id` IS NOT NULL)
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `post_likes` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `post_id` BIGINT UNSIGNED NOT NULL,
  `account_id` BIGINT UNSIGNED NOT NULL,
  `student_id` BIGINT UNSIGNED NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_post_likes_post_account` (`post_id`, `account_id`),
  KEY `idx_post_likes_account_created_at` (`account_id`, `created_at`),
  CONSTRAINT `fk_post_likes_post` FOREIGN KEY (`post_id`) REFERENCES `feed_posts` (`id`),
  CONSTRAINT `fk_post_likes_account` FOREIGN KEY (`account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `fk_post_likes_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `comment_likes` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `comment_id` BIGINT UNSIGNED NOT NULL,
  `account_id` BIGINT UNSIGNED NOT NULL,
  `student_id` BIGINT UNSIGNED NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_comment_likes_comment_account` (`comment_id`, `account_id`),
  KEY `idx_comment_likes_account_created_at` (`account_id`, `created_at`),
  CONSTRAINT `fk_comment_likes_comment` FOREIGN KEY (`comment_id`) REFERENCES `feed_comments` (`id`),
  CONSTRAINT `fk_comment_likes_account` FOREIGN KEY (`account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `fk_comment_likes_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `knowledge_categories` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `code` VARCHAR(50) NOT NULL,
  `name` VARCHAR(80) NOT NULL,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `is_enabled` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_knowledge_categories_code` (`code`),
  KEY `idx_knowledge_categories_sort_order_id` (`sort_order`, `id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `knowledge_contents` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `category_id` BIGINT UNSIGNED NOT NULL,
  `cover_asset_id` BIGINT UNSIGNED NULL,
  `title` VARCHAR(120) NOT NULL,
  `summary` VARCHAR(255) NULL,
  `body_json` JSON NOT NULL,
  `status` ENUM('DRAFT', 'PUBLISHED', 'OFFLINE') NOT NULL DEFAULT 'DRAFT',
  `is_featured` TINYINT(1) NOT NULL DEFAULT 0,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `published_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  KEY `idx_knowledge_contents_category_status_published_at` (`category_id`, `status`, `published_at`, `id`),
  KEY `idx_knowledge_contents_featured_sort_order_id` (`is_featured`, `sort_order`, `id`),
  CONSTRAINT `fk_knowledge_contents_category` FOREIGN KEY (`category_id`) REFERENCES `knowledge_categories` (`id`),
  CONSTRAINT `fk_knowledge_contents_cover_asset` FOREIGN KEY (`cover_asset_id`) REFERENCES `media_assets` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `reward_order_status_logs` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `reward_order_id` BIGINT UNSIGNED NOT NULL,
  `actor_account_id` BIGINT UNSIGNED NOT NULL,
  `from_status` ENUM('PENDING', 'APPROVED', 'REJECTED', 'FULFILLING', 'SHIPPED', 'COMPLETED', 'CANCELLED') NULL,
  `to_status` ENUM('PENDING', 'APPROVED', 'REJECTED', 'FULFILLING', 'SHIPPED', 'COMPLETED', 'CANCELLED') NOT NULL,
  `note` VARCHAR(255) NULL,
  `payload_json` JSON NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  KEY `idx_reward_order_status_logs_order_created_at` (`reward_order_id`, `created_at`),
  CONSTRAINT `fk_reward_order_status_logs_order` FOREIGN KEY (`reward_order_id`) REFERENCES `reward_orders` (`id`),
  CONSTRAINT `fk_reward_order_status_logs_actor` FOREIGN KEY (`actor_account_id`) REFERENCES `accounts` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `notification_messages` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `recipient_account_id` BIGINT UNSIGNED NOT NULL,
  `recipient_student_id` BIGINT UNSIGNED NULL,
  `type` ENUM('SYSTEM', 'AUDIT', 'SOCIAL', 'REWARD', 'SEASON') NOT NULL DEFAULT 'SYSTEM',
  `title` VARCHAR(120) NOT NULL,
  `content` TEXT NOT NULL,
  `biz_type` VARCHAR(40) NULL,
  `biz_id` BIGINT UNSIGNED NULL,
  `status` ENUM('UNREAD', 'READ', 'ARCHIVED') NOT NULL DEFAULT 'UNREAD',
  `read_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  KEY `idx_notification_messages_account_status_created` (`recipient_account_id`, `status`, `created_at`, `id`),
  KEY `idx_notification_messages_student_status_created` (`recipient_student_id`, `status`, `created_at`),
  CONSTRAINT `fk_notification_messages_account` FOREIGN KEY (`recipient_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `fk_notification_messages_student` FOREIGN KEY (`recipient_student_id`) REFERENCES `students` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `system_settings` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `setting_key` VARCHAR(80) NOT NULL,
  `value_type` ENUM('STRING', 'NUMBER', 'BOOLEAN', 'JSON') NOT NULL,
  `value_json` JSON NOT NULL,
  `description` VARCHAR(255) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_system_settings_setting_key` (`setting_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `domain_event_outbox` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `event_type` VARCHAR(80) NOT NULL,
  `aggregate_type` VARCHAR(80) NOT NULL,
  `aggregate_id` VARCHAR(80) NOT NULL,
  `payload_json` JSON NOT NULL,
  `status` ENUM('PENDING', 'PROCESSING', 'SUCCEEDED', 'FAILED', 'DEAD') NOT NULL DEFAULT 'PENDING',
  `available_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `processed_at` DATETIME(3) NULL,
  `retry_count` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `last_error` VARCHAR(255) NULL,
  `created_by_account_id` BIGINT UNSIGNED NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  KEY `idx_domain_event_outbox_status_available_at` (`status`, `available_at`, `id`),
  KEY `idx_domain_event_outbox_aggregate` (`aggregate_type`, `aggregate_id`),
  CONSTRAINT `fk_domain_event_outbox_created_by` FOREIGN KEY (`created_by_account_id`) REFERENCES `accounts` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
