-- I2 信用评价：只有已完成订单的买卖双方可以各评价对方一次。
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS trade_review (
  id BIGINT NOT NULL AUTO_INCREMENT,
  order_id BIGINT NOT NULL,
  reviewer_id BIGINT NOT NULL,
  reviewee_id BIGINT NOT NULL,
  reviewer_role VARCHAR(10) NOT NULL,
  rating TINYINT NOT NULL,
  content VARCHAR(500) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_trade_review_order_reviewer (order_id, reviewer_id),
  KEY idx_trade_review_reviewee (reviewee_id, created_at),
  KEY idx_trade_review_reviewer (reviewer_id, created_at),
  CONSTRAINT fk_trade_review_order FOREIGN KEY (order_id) REFERENCES trade_order (id),
  CONSTRAINT fk_trade_review_reviewer FOREIGN KEY (reviewer_id) REFERENCES `user` (id),
  CONSTRAINT fk_trade_review_reviewee FOREIGN KEY (reviewee_id) REFERENCES `user` (id),
  CONSTRAINT chk_trade_review_rating CHECK (rating BETWEEN 1 AND 5),
  CONSTRAINT chk_trade_review_parties CHECK (reviewer_id <> reviewee_id),
  CONSTRAINT chk_trade_review_role CHECK (reviewer_role IN ('BUYER', 'SELLER'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
