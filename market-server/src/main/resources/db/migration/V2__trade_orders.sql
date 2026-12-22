-- I1 交易闭环：订单、状态历史、幂等、通知、订单会话
-- 订单价格是商品挂牌价快照；平台不处理在线支付，线下面交由买家确认完成。
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS trade_order (
  id BIGINT NOT NULL AUTO_INCREMENT,
  order_no VARCHAR(32) NOT NULL,
  product_id BIGINT NOT NULL,
  buyer_id BIGINT NOT NULL,
  seller_id BIGINT NOT NULL,
  product_title VARCHAR(100) NOT NULL,
  product_price DECIMAL(10,2) NOT NULL,
  product_condition VARCHAR(20) NOT NULL,
  product_cover VARCHAR(500) NULL,
  status VARCHAR(20) NOT NULL,
  meet_place VARCHAR(200) NULL,
  meet_time DATETIME NULL,
  buyer_note VARCHAR(500) NULL,
  cancel_reason VARCHAR(500) NULL,
  expires_at DATETIME NULL,
  accepted_at DATETIME NULL,
  handed_over_at DATETIME NULL,
  completed_at DATETIME NULL,
  cancelled_at DATETIME NULL,
  version INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  active_product_id BIGINT GENERATED ALWAYS AS (
    CASE WHEN status IN ('PENDING_SELLER', 'CONFIRMED', 'HANDED_OVER') THEN product_id ELSE NULL END
  ) STORED,
  PRIMARY KEY (id),
  UNIQUE KEY uk_trade_order_no (order_no),
  UNIQUE KEY uk_trade_order_active_product (active_product_id),
  KEY idx_trade_order_buyer (buyer_id, status, created_at),
  KEY idx_trade_order_seller (seller_id, status, created_at),
  KEY idx_trade_order_status_expire (status, expires_at),
  KEY idx_trade_order_product (product_id),
  CONSTRAINT chk_trade_order_price CHECK (product_price >= 0.01),
  CONSTRAINT chk_trade_order_parties CHECK (buyer_id <> seller_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS order_status_history (
  id BIGINT NOT NULL AUTO_INCREMENT,
  order_id BIGINT NOT NULL,
  from_status VARCHAR(20) NULL,
  to_status VARCHAR(20) NOT NULL,
  operator_id BIGINT NULL,
  operator_role VARCHAR(20) NOT NULL,
  reason VARCHAR(500) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_order_history_order_created (order_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS idempotency_record (
  id BIGINT NOT NULL AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  scope VARCHAR(50) NOT NULL,
  idempotency_key VARCHAR(128) NOT NULL,
  request_hash CHAR(64) NOT NULL,
  response_json LONGTEXT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_idempotency_user_scope_key (user_id, scope, idempotency_key),
  KEY idx_idempotency_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS notification (
  id BIGINT NOT NULL AUTO_INCREMENT,
  user_id BIGINT NOT NULL,
  type VARCHAR(30) NOT NULL,
  title VARCHAR(120) NOT NULL,
  content VARCHAR(500) NOT NULL,
  related_type VARCHAR(30) NULL,
  related_id BIGINT NULL,
  read_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_notification_user_unread (user_id, read_at, created_at),
  KEY idx_notification_related (related_type, related_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS trade_order_message (
  id BIGINT NOT NULL AUTO_INCREMENT,
  order_id BIGINT NOT NULL,
  sender_id BIGINT NOT NULL,
  content VARCHAR(500) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_order_message_order_created (order_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
