CREATE TABLE `coffee_stores` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `code` VARCHAR(50) NOT NULL,
  `name` VARCHAR(120) NOT NULL,
  `phone` VARCHAR(20) NULL,
  `address` VARCHAR(255) NOT NULL,
  `status` ENUM('ACTIVE', 'INACTIVE') NOT NULL DEFAULT 'ACTIVE',
  `currency_code` CHAR(3) NOT NULL DEFAULT 'CNY',
  `business_hours_json` JSON NULL,
  `pickup_prefix` VARCHAR(10) NOT NULL DEFAULT 'A',
  `pickup_sequence_padding` SMALLINT UNSIGNED NOT NULL DEFAULT 3,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_stores_code` (`code`),
  KEY `idx_coffee_stores_status_created_at` (`status`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_store_administrators` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `store_id` BIGINT UNSIGNED NOT NULL,
  `account_id` BIGINT UNSIGNED NOT NULL,
  `employee_code` VARCHAR(40) NOT NULL,
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_store_administrators_account_id` (`account_id`),
  UNIQUE KEY `uk_coffee_store_administrators_employee_code` (`employee_code`),
  KEY `idx_coffee_store_administrators_store_active_id` (`store_id`, `is_active`, `id`),
  CONSTRAINT `fk_coffee_store_administrators_store` FOREIGN KEY (`store_id`) REFERENCES `coffee_stores` (`id`),
  CONSTRAINT `fk_coffee_store_administrators_account` FOREIGN KEY (`account_id`) REFERENCES `accounts` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_store_tables` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `store_id` BIGINT UNSIGNED NOT NULL,
  `code` VARCHAR(20) NOT NULL,
  `name` VARCHAR(40) NOT NULL,
  `area_label` VARCHAR(40) NULL,
  `capacity` SMALLINT UNSIGNED NULL,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `is_default` TINYINT(1) NOT NULL DEFAULT 0,
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_store_tables_store_code` (`store_id`, `code`),
  KEY `idx_coffee_store_tables_store_active_sort` (`store_id`, `is_active`, `sort_order`, `id`),
  CONSTRAINT `fk_coffee_store_tables_store` FOREIGN KEY (`store_id`) REFERENCES `coffee_stores` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_categories` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `store_id` BIGINT UNSIGNED NOT NULL,
  `code` VARCHAR(50) NOT NULL,
  `name` VARCHAR(80) NOT NULL,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `is_enabled` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_categories_store_code` (`store_id`, `code`),
  KEY `idx_coffee_categories_store_enabled_sort` (`store_id`, `is_enabled`, `sort_order`, `id`),
  CONSTRAINT `fk_coffee_categories_store` FOREIGN KEY (`store_id`) REFERENCES `coffee_stores` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_products` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `store_id` BIGINT UNSIGNED NOT NULL,
  `category_id` BIGINT UNSIGNED NOT NULL,
  `image_asset_id` BIGINT UNSIGNED NULL,
  `code` VARCHAR(50) NOT NULL,
  `name` VARCHAR(120) NOT NULL,
  `description` TEXT NULL,
  `status` ENUM('ACTIVE', 'OFF_SHELF', 'SOLD_OUT') NOT NULL DEFAULT 'ACTIVE',
  `base_price` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  `stock_quantity` INT UNSIGNED NOT NULL DEFAULT 0,
  `sold_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `is_recommend` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_products_store_code` (`store_id`, `code`),
  KEY `idx_coffee_products_store_category_status_sort` (`store_id`, `category_id`, `status`, `sort_order`, `id`),
  KEY `idx_coffee_products_store_recommend_status_sort` (`store_id`, `is_recommend`, `status`, `sort_order`, `id`),
  CONSTRAINT `fk_coffee_products_store` FOREIGN KEY (`store_id`) REFERENCES `coffee_stores` (`id`),
  CONSTRAINT `fk_coffee_products_category` FOREIGN KEY (`category_id`) REFERENCES `coffee_categories` (`id`),
  CONSTRAINT `fk_coffee_products_image_asset` FOREIGN KEY (`image_asset_id`) REFERENCES `media_assets` (`id`),
  CONSTRAINT `ck_coffee_products_price_non_negative` CHECK (`base_price` >= 0),
  CONSTRAINT `ck_coffee_products_inventory_non_negative` CHECK (`stock_quantity` >= `sold_count`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_spec_groups` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `store_id` BIGINT UNSIGNED NOT NULL,
  `code` VARCHAR(50) NOT NULL,
  `name` VARCHAR(80) NOT NULL,
  `selection_mode` ENUM('SINGLE', 'MULTIPLE') NOT NULL DEFAULT 'SINGLE',
  `description` VARCHAR(255) NULL,
  `is_enabled` TINYINT(1) NOT NULL DEFAULT 1,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_spec_groups_store_code` (`store_id`, `code`),
  KEY `idx_coffee_spec_groups_store_enabled_sort` (`store_id`, `is_enabled`, `sort_order`, `id`),
  CONSTRAINT `fk_coffee_spec_groups_store` FOREIGN KEY (`store_id`) REFERENCES `coffee_stores` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_spec_items` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `group_id` BIGINT UNSIGNED NOT NULL,
  `code` VARCHAR(50) NOT NULL,
  `name` VARCHAR(80) NOT NULL,
  `price_delta` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  `is_default` TINYINT(1) NOT NULL DEFAULT 0,
  `is_enabled` TINYINT(1) NOT NULL DEFAULT 1,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_spec_items_group_code` (`group_id`, `code`),
  KEY `idx_coffee_spec_items_group_enabled_sort` (`group_id`, `is_enabled`, `sort_order`, `id`),
  CONSTRAINT `fk_coffee_spec_items_group` FOREIGN KEY (`group_id`) REFERENCES `coffee_spec_groups` (`id`),
  CONSTRAINT `ck_coffee_spec_items_price_delta_non_negative` CHECK (`price_delta` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_product_spec_bindings` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `product_id` BIGINT UNSIGNED NOT NULL,
  `spec_group_id` BIGINT UNSIGNED NOT NULL,
  `is_required` TINYINT(1) NOT NULL DEFAULT 0,
  `min_selections` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `max_selections` SMALLINT UNSIGNED NOT NULL DEFAULT 1,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_product_spec_bindings_product_group` (`product_id`, `spec_group_id`),
  KEY `idx_coffee_product_spec_bindings_product_sort` (`product_id`, `sort_order`, `id`),
  KEY `idx_coffee_product_spec_bindings_group_id` (`spec_group_id`),
  CONSTRAINT `fk_coffee_product_spec_bindings_product` FOREIGN KEY (`product_id`) REFERENCES `coffee_products` (`id`),
  CONSTRAINT `fk_coffee_product_spec_bindings_group` FOREIGN KEY (`spec_group_id`) REFERENCES `coffee_spec_groups` (`id`),
  CONSTRAINT `ck_coffee_product_spec_bindings_range` CHECK (`min_selections` <= `max_selections`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_orders` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `order_no` VARCHAR(40) NOT NULL,
  `store_id` BIGINT UNSIGNED NOT NULL,
  `table_id` BIGINT UNSIGNED NULL,
  `created_by_account_id` BIGINT UNSIGNED NOT NULL,
  `fulfillment_type` ENUM('DINE_IN', 'TAKEAWAY') NOT NULL,
  `status` ENUM('WAITING_PREPARATION', 'PREPARING', 'COMPLETED', 'CANCELLED', 'REFUNDED') NOT NULL DEFAULT 'WAITING_PREPARATION',
  `payment_status` ENUM('PENDING', 'PAID', 'PARTIALLY_REFUNDED', 'REFUNDED', 'VOIDED') NOT NULL DEFAULT 'PENDING',
  `refund_status` ENUM('NONE', 'PARTIAL', 'FULL') NOT NULL DEFAULT 'NONE',
  `business_date` DATE NOT NULL,
  `pickup_sequence` INT UNSIGNED NOT NULL,
  `pickup_code` VARCHAR(20) NOT NULL,
  `table_no_snapshot` VARCHAR(20) NULL,
  `customer_note` VARCHAR(255) NULL,
  `item_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `subtotal_amount` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  `spec_amount` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  `total_amount` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  `paid_amount` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  `refunded_amount` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  `placed_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `started_preparing_at` DATETIME(3) NULL,
  `completed_at` DATETIME(3) NULL,
  `cancelled_at` DATETIME(3) NULL,
  `refunded_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_orders_order_no` (`order_no`),
  UNIQUE KEY `uk_coffee_orders_store_business_date_pickup_sequence` (`store_id`, `business_date`, `pickup_sequence`),
  UNIQUE KEY `uk_coffee_orders_store_business_date_pickup_code` (`store_id`, `business_date`, `pickup_code`),
  KEY `idx_coffee_orders_store_status_placed_at` (`store_id`, `status`, `placed_at`, `id`),
  KEY `idx_coffee_orders_store_payment_refund_placed` (`store_id`, `payment_status`, `refund_status`, `placed_at`, `id`),
  KEY `idx_coffee_orders_store_fulfillment_business_pickup` (`store_id`, `fulfillment_type`, `business_date`, `pickup_sequence`),
  KEY `idx_coffee_orders_table_status_placed_at` (`table_id`, `status`, `placed_at`),
  CONSTRAINT `fk_coffee_orders_store` FOREIGN KEY (`store_id`) REFERENCES `coffee_stores` (`id`),
  CONSTRAINT `fk_coffee_orders_table` FOREIGN KEY (`table_id`) REFERENCES `coffee_store_tables` (`id`),
  CONSTRAINT `fk_coffee_orders_creator_account` FOREIGN KEY (`created_by_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `ck_coffee_orders_amounts` CHECK (
    `item_count` >= 0
    AND `subtotal_amount` >= 0
    AND `spec_amount` >= 0
    AND `total_amount` >= 0
    AND `paid_amount` >= 0
    AND `refunded_amount` >= 0
    AND `subtotal_amount` + `spec_amount` = `total_amount`
    AND `paid_amount` >= `refunded_amount`
  ),
  CONSTRAINT `ck_coffee_orders_table_rule` CHECK (
    (`fulfillment_type` = 'DINE_IN' AND `table_id` IS NOT NULL AND `table_no_snapshot` IS NOT NULL)
    OR (`fulfillment_type` = 'TAKEAWAY' AND `table_id` IS NULL AND `table_no_snapshot` IS NULL)
  ),
  CONSTRAINT `ck_coffee_orders_status_timestamps` CHECK (
    (`status` <> 'PREPARING' OR `started_preparing_at` IS NOT NULL)
    AND (`status` <> 'COMPLETED' OR `completed_at` IS NOT NULL)
    AND (`status` <> 'CANCELLED' OR `cancelled_at` IS NOT NULL)
    AND (`status` <> 'REFUNDED' OR `refunded_at` IS NOT NULL)
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_order_items` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `order_id` BIGINT UNSIGNED NOT NULL,
  `product_id` BIGINT UNSIGNED NULL,
  `product_code_snapshot` VARCHAR(50) NOT NULL,
  `product_name_snapshot` VARCHAR(120) NOT NULL,
  `base_price_snapshot` DECIMAL(10, 2) NOT NULL,
  `quantity` INT UNSIGNED NOT NULL DEFAULT 1,
  `spec_price_snapshot` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  `unit_price_snapshot` DECIMAL(10, 2) NOT NULL,
  `line_total_amount` DECIMAL(10, 2) NOT NULL,
  `remark` VARCHAR(255) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  KEY `idx_coffee_order_items_order_created_at` (`order_id`, `created_at`, `id`),
  KEY `idx_coffee_order_items_product_id` (`product_id`),
  CONSTRAINT `fk_coffee_order_items_order` FOREIGN KEY (`order_id`) REFERENCES `coffee_orders` (`id`),
  CONSTRAINT `fk_coffee_order_items_product` FOREIGN KEY (`product_id`) REFERENCES `coffee_products` (`id`),
  CONSTRAINT `ck_coffee_order_items_amounts` CHECK (
    `base_price_snapshot` >= 0
    AND `spec_price_snapshot` >= 0
    AND `unit_price_snapshot` = `base_price_snapshot` + `spec_price_snapshot`
    AND `line_total_amount` = `unit_price_snapshot` * `quantity`
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_order_item_spec_snapshots` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `order_item_id` BIGINT UNSIGNED NOT NULL,
  `spec_group_id` BIGINT UNSIGNED NULL,
  `spec_item_id` BIGINT UNSIGNED NULL,
  `group_name_snapshot` VARCHAR(80) NOT NULL,
  `item_name_snapshot` VARCHAR(80) NOT NULL,
  `price_delta_snapshot` DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
  `sort_order` SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  KEY `idx_coffee_order_item_spec_snapshots_order_item_sort` (`order_item_id`, `sort_order`, `id`),
  KEY `idx_coffee_order_item_spec_snapshots_group_id` (`spec_group_id`),
  KEY `idx_coffee_order_item_spec_snapshots_item_id` (`spec_item_id`),
  CONSTRAINT `fk_coffee_order_item_spec_snapshots_order_item` FOREIGN KEY (`order_item_id`) REFERENCES `coffee_order_items` (`id`),
  CONSTRAINT `fk_coffee_order_item_spec_snapshots_group` FOREIGN KEY (`spec_group_id`) REFERENCES `coffee_spec_groups` (`id`),
  CONSTRAINT `fk_coffee_order_item_spec_snapshots_item` FOREIGN KEY (`spec_item_id`) REFERENCES `coffee_spec_items` (`id`),
  CONSTRAINT `ck_coffee_order_item_spec_snapshots_price_non_negative` CHECK (`price_delta_snapshot` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_payment_records` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `order_id` BIGINT UNSIGNED NOT NULL,
  `operated_by_account_id` BIGINT UNSIGNED NOT NULL,
  `payment_method` ENUM('VIRTUAL', 'CASH', 'WECHAT', 'ALIPAY', 'CARD') NOT NULL,
  `status` ENUM('PENDING', 'PAID', 'PARTIALLY_REFUNDED', 'REFUNDED', 'VOIDED') NOT NULL DEFAULT 'PENDING',
  `amount` DECIMAL(10, 2) NOT NULL,
  `transaction_no` VARCHAR(64) NULL,
  `channel_reference` VARCHAR(120) NULL,
  `paid_at` DATETIME(3) NULL,
  `remark` VARCHAR(255) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_payment_records_transaction_no` (`transaction_no`),
  KEY `idx_coffee_payment_records_order_status_created` (`order_id`, `status`, `created_at`, `id`),
  KEY `idx_coffee_payment_records_operator_created` (`operated_by_account_id`, `created_at`),
  CONSTRAINT `fk_coffee_payment_records_order` FOREIGN KEY (`order_id`) REFERENCES `coffee_orders` (`id`),
  CONSTRAINT `fk_coffee_payment_records_operator_account` FOREIGN KEY (`operated_by_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `ck_coffee_payment_records_amount_positive` CHECK (`amount` >= 0),
  CONSTRAINT `ck_coffee_payment_records_paid_at` CHECK (`status` <> 'PAID' OR `paid_at` IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_refund_records` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `order_id` BIGINT UNSIGNED NOT NULL,
  `payment_record_id` BIGINT UNSIGNED NULL,
  `operated_by_account_id` BIGINT UNSIGNED NOT NULL,
  `refund_no` VARCHAR(40) NOT NULL,
  `status` ENUM('PENDING', 'SUCCEEDED', 'FAILED', 'CANCELLED') NOT NULL DEFAULT 'PENDING',
  `refund_amount` DECIMAL(10, 2) NOT NULL,
  `reason` VARCHAR(255) NULL,
  `requested_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `processed_at` DATETIME(3) NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_refund_records_refund_no` (`refund_no`),
  KEY `idx_coffee_refund_records_order_status_requested` (`order_id`, `status`, `requested_at`, `id`),
  KEY `idx_coffee_refund_records_payment_record_id` (`payment_record_id`),
  KEY `idx_coffee_refund_records_operator_requested` (`operated_by_account_id`, `requested_at`),
  CONSTRAINT `fk_coffee_refund_records_order` FOREIGN KEY (`order_id`) REFERENCES `coffee_orders` (`id`),
  CONSTRAINT `fk_coffee_refund_records_payment_record` FOREIGN KEY (`payment_record_id`) REFERENCES `coffee_payment_records` (`id`),
  CONSTRAINT `fk_coffee_refund_records_operator_account` FOREIGN KEY (`operated_by_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `ck_coffee_refund_records_amount_positive` CHECK (`refund_amount` > 0),
  CONSTRAINT `ck_coffee_refund_records_processed_at` CHECK (`status` <> 'SUCCEEDED' OR `processed_at` IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_status_logs` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `order_id` BIGINT UNSIGNED NULL,
  `payment_record_id` BIGINT UNSIGNED NULL,
  `refund_record_id` BIGINT UNSIGNED NULL,
  `actor_account_id` BIGINT UNSIGNED NOT NULL,
  `log_type` ENUM('ORDER', 'PAYMENT', 'REFUND') NOT NULL,
  `from_status` VARCHAR(40) NULL,
  `to_status` VARCHAR(40) NOT NULL,
  `note` VARCHAR(255) NULL,
  `payload_json` JSON NULL,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  KEY `idx_coffee_status_logs_order_created_at` (`order_id`, `created_at`),
  KEY `idx_coffee_status_logs_payment_created_at` (`payment_record_id`, `created_at`),
  KEY `idx_coffee_status_logs_refund_created_at` (`refund_record_id`, `created_at`),
  KEY `idx_coffee_status_logs_actor_created_at` (`actor_account_id`, `created_at`),
  KEY `idx_coffee_status_logs_type_created_at` (`log_type`, `created_at`),
  CONSTRAINT `fk_coffee_status_logs_order` FOREIGN KEY (`order_id`) REFERENCES `coffee_orders` (`id`),
  CONSTRAINT `fk_coffee_status_logs_payment_record` FOREIGN KEY (`payment_record_id`) REFERENCES `coffee_payment_records` (`id`),
  CONSTRAINT `fk_coffee_status_logs_refund_record` FOREIGN KEY (`refund_record_id`) REFERENCES `coffee_refund_records` (`id`),
  CONSTRAINT `fk_coffee_status_logs_actor_account` FOREIGN KEY (`actor_account_id`) REFERENCES `accounts` (`id`),
  CONSTRAINT `ck_coffee_status_logs_target_present` CHECK (
    ((`order_id` IS NOT NULL) + (`payment_record_id` IS NOT NULL) + (`refund_record_id` IS NOT NULL)) >= 1
  )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `coffee_daily_sequences` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `store_id` BIGINT UNSIGNED NOT NULL,
  `sequence_type` ENUM('PICKUP_NUMBER') NOT NULL,
  `business_date` DATE NOT NULL,
  `current_value` INT UNSIGNED NOT NULL DEFAULT 0,
  `created_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  `updated_at` DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_coffee_daily_sequences_store_type_date` (`store_id`, `sequence_type`, `business_date`),
  KEY `idx_coffee_daily_sequences_store_type_updated` (`store_id`, `sequence_type`, `updated_at`),
  CONSTRAINT `fk_coffee_daily_sequences_store` FOREIGN KEY (`store_id`) REFERENCES `coffee_stores` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
