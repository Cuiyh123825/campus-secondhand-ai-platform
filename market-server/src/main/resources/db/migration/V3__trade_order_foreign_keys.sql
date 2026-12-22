-- I1 follow-up: enforce referential integrity for the new trade tables.
-- V2 is already applied in local/history databases, so the constraints live in a
-- separate forward-only migration instead of being added to V2.
SET NAMES utf8mb4;

ALTER TABLE trade_order
  ADD CONSTRAINT fk_trade_order_product FOREIGN KEY (product_id) REFERENCES product (id),
  ADD CONSTRAINT fk_trade_order_buyer FOREIGN KEY (buyer_id) REFERENCES `user` (id),
  ADD CONSTRAINT fk_trade_order_seller FOREIGN KEY (seller_id) REFERENCES `user` (id);

ALTER TABLE order_status_history
  ADD CONSTRAINT fk_order_history_order FOREIGN KEY (order_id) REFERENCES trade_order (id),
  ADD CONSTRAINT fk_order_history_operator FOREIGN KEY (operator_id) REFERENCES `user` (id);

ALTER TABLE idempotency_record
  ADD CONSTRAINT fk_idempotency_user FOREIGN KEY (user_id) REFERENCES `user` (id);

ALTER TABLE notification
  ADD CONSTRAINT fk_notification_user FOREIGN KEY (user_id) REFERENCES `user` (id);

ALTER TABLE trade_order_message
  ADD CONSTRAINT fk_order_message_order FOREIGN KEY (order_id) REFERENCES trade_order (id),
  ADD CONSTRAINT fk_order_message_sender FOREIGN KEY (sender_id) REFERENCES `user` (id);
