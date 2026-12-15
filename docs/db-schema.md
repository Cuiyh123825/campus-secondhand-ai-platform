# 数据库设计

MySQL 8.x，字符集 `utf8mb4`，数据库 `campus_market`（演示）与 `campus_market_it`（测试）。

## 表

### `user`

| 字段 | 说明 |
| --- | --- |
| id | 主键 |
| username | 唯一，登录名 |
| password_hash | BCrypt 哈希 |
| nickname | 展示昵称 |
| role | `USER` / `ADMIN` |
| created_at / updated_at | 时间字段 |

### `category`

| 字段 | 说明 |
| --- | --- |
| id | 主键 |
| name | 分类名，唯一 |
| sort | 排序值 |

### `product`

| 字段 | 说明 |
| --- | --- |
| id | 主键 |
| user_id | 发布者 |
| category_id | 分类 |
| title / description | 标题与描述 |
| price / original_price | 现价与原价 |
| item_condition | `NEW`(全新) / `LIKE_NEW`(九成新) / `GOOD`(七成新) / `FAIR`(五成新及以下)；接口字段名为 `condition` |
| cover_image | 封面图 URL，可空 |
| status | `ON_SALE` / `OFF_SHELF` |
| deleted | 逻辑删除标记 |
| created_at / updated_at | 时间字段 |

索引：
- `idx_product_status_category_created (status, category_id, created_at)`：在售列表按状态、分类筛选和排序。
- `idx_product_user_created (user_id, created_at)`：我的发布列表。

关键词搜索使用 `LIKE '%kw%'`（标题/描述），**不声明**其主要走索引；索引收益只针对状态/分类/时间排序。

### `product_favorite`

| 字段 | 说明 |
| --- | --- |
| id | 主键 |
| user_id / product_id | 收藏关系 |
| created_at | 收藏时间 |

约束/索引：`UNIQUE(user_id, product_id)`、`INDEX(product_id)`。

### `product_message`

扁平化留言设计：

| 字段 | 说明 |
| --- | --- |
| id | 主键 |
| product_id | 所属商品 |
| user_id | 留言人 |
| root_id | 根留言 ID；根留言自身为 0，子回复统一指向根留言 |
| reply_to_user_id | 可选，被回复的用户 |
| content | 留言内容 |
| created_at | 留言时间 |

索引：`(product_id, created_at)`、`(root_id)`。接口层按根留言聚合，批量填充用户信息，避免 N+1。

### `sensitive_word`

| 字段 | 说明 |
| --- | --- |
| id | 主键 |
| word | 敏感词，唯一 |
| created_at | 创建时间 |

## 种子数据

- `deploy/sql/create-databases.sql`：创建演示库和测试库。
- `deploy/sql/schema.sql`：所有表与索引。
- `deploy/sql/seed-base.sql`：分类、基础敏感词（两个库都执行）。
- `deploy/sql/seed-demo.sql`：演示用户与演示商品（只执行到演示库）。

管理员账号不写死在 SQL 中，由项目一启动时根据环境变量 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 初始化。
