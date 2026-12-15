-- 演示数据：仅执行到演示库 campus_market
-- 演示账号：demo / admin123（BCrypt 哈希在 M1 阶段用实际依赖复核）
SET NAMES utf8mb4;

INSERT IGNORE INTO `user` (id, username, password_hash, nickname, role)
VALUES (1, 'demo', '$2a$10$7JB720yubVSZvUI0rEqK/.VqGOZTH.ulu33dHOiBE8ByOhJIrdAu2', '演示同学', 'USER');

SET @demo_id = (SELECT id FROM `user` WHERE username = 'demo');

INSERT INTO product (user_id, category_id, title, description, price, original_price, item_condition, cover_image, status)
SELECT @demo_id, 1, '九成新蓝牙耳机', '功能正常，配件齐全，仅拆封使用。', 120.00, 199.00, 'LIKE_NEW', NULL, 'ON_SALE'
WHERE @demo_id IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM product WHERE title = '九成新蓝牙耳机' AND user_id = @demo_id);

INSERT INTO product (user_id, category_id, title, description, price, original_price, item_condition, cover_image, status)
SELECT @demo_id, 2, '高等数学教材（第七版）', '有少量笔记，不影响阅读。', 18.00, 45.00, 'GOOD', NULL, 'ON_SALE'
WHERE @demo_id IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM product WHERE title = '高等数学教材（第七版）' AND user_id = @demo_id);

INSERT INTO product (user_id, category_id, title, description, price, original_price, item_condition, cover_image, status)
SELECT @demo_id, 4, '校园代步自行车', '九成新，刹车灵敏，适合校内通勤。', 350.00, 699.00, 'LIKE_NEW', NULL, 'ON_SALE'
WHERE @demo_id IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM product WHERE title = '校园代步自行车' AND user_id = @demo_id);
