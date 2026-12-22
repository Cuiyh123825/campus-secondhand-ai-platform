-- I3 运营基础：举报、管理员审计、用户禁用。
SET NAMES utf8mb4;

ALTER TABLE `user`
  ADD COLUMN disabled TINYINT NOT NULL DEFAULT 0 COMMENT '0 正常，1 已禁用';

CREATE TABLE IF NOT EXISTS trade_report (
  id BIGINT NOT NULL AUTO_INCREMENT,
  reporter_id BIGINT NOT NULL,
  target_type VARCHAR(20) NOT NULL COMMENT 'PRODUCT/USER',
  target_id BIGINT NOT NULL,
  reason VARCHAR(500) NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'OPEN' COMMENT 'OPEN/RESOLVED/DISMISSED',
  handler_id BIGINT NULL,
  handle_note VARCHAR(500) NULL,
  handled_at DATETIME NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_trade_report_reporter_target (reporter_id, target_type, target_id),
  KEY idx_trade_report_status_created (status, created_at),
  KEY idx_trade_report_target (target_type, target_id),
  CONSTRAINT fk_trade_report_reporter FOREIGN KEY (reporter_id) REFERENCES `user` (id),
  CONSTRAINT fk_trade_report_handler FOREIGN KEY (handler_id) REFERENCES `user` (id),
  CONSTRAINT chk_trade_report_target_type CHECK (target_type IN ('PRODUCT', 'USER')),
  CONSTRAINT chk_trade_report_status CHECK (status IN ('OPEN', 'RESOLVED', 'DISMISSED'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS admin_audit_log (
  id BIGINT NOT NULL AUTO_INCREMENT,
  admin_id BIGINT NOT NULL,
  action VARCHAR(50) NOT NULL,
  target_type VARCHAR(20) NULL,
  target_id BIGINT NULL,
  detail VARCHAR(500) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_admin_audit_admin_created (admin_id, created_at),
  KEY idx_admin_audit_target (target_type, target_id),
  KEY idx_admin_audit_created (created_at),
  CONSTRAINT fk_admin_audit_admin FOREIGN KEY (admin_id) REFERENCES `user` (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
