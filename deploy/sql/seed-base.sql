-- 基础种子：分类与敏感词。演示库、测试库各执行一次
SET NAMES utf8mb4;

INSERT IGNORE INTO category (id, name, sort) VALUES
  (1, '数码', 1),
  (2, '图书', 2),
  (3, '服饰', 3),
  (4, '运动户外', 4),
  (5, '生活用品', 5),
  (6, '其他', 6);

INSERT IGNORE INTO sensitive_word (word) VALUES
  ('代考'),
  ('代写'),
  ('办证'),
  ('刷单'),
  ('出售答案'),
  ('枪支'),
  ('毒品'),
  ('赌博');
