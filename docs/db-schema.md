# 数据库设计

MySQL 8.x，字符集 `utf8mb4`，数据库 `campus_market`（演示）与 `campus_market_it`（测试）。

I1 起表结构由项目一启动时的 Flyway 管理：`market-server/src/main/resources/db/migration/V1__baseline.sql` 是 M0-M5 历史基线，`V2__trade_orders.sql` 是 I1 交易表，`V3__trade_order_foreign_keys.sql` 为交易表补充必要外键，`V4__trade_reviews.sql` 为 I2 的完成订单评价表，`V5__reports_audit_and_user_disable.sql` 为 I3 的举报、管理员审计和用户禁用字段。旧本地库按 `baseline-on-migrate` 以 V1 为基线后应用 V2–V5；全新库从 V1 顺序执行。`deploy/sql/schema.sql` 保留为旧的手工初始化和文档参照，不再承载新增迁移。订单的活跃商品约束由生成列和唯一索引兜底；外键约束交易订单/历史/会话/评价与商品、用户的关系。I4 的图片上传只写本机文件系统，**不新增数据表、不新增 Flyway 迁移**。

## 表

### `user`

| 字段 | 说明 |
| --- | --- |
| id | 主键 |
| username | 唯一，登录名 |
| password_hash | BCrypt 哈希 |
| nickname | 展示昵称 |
| role | `USER` / `ADMIN` |
| disabled | 是否被管理员禁用；禁用后登录和旧 token 均失效，默认 0 |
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
| status | `ON_SALE` / `OFF_SHELF` / `RESERVED` / `SOLD`；`RESERVED`/`SOLD` 由订单流程维护 |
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

### `trade_order`

订单只记录线下面交，不包含支付或资金托管。

| 字段 | 说明 |
| --- | --- |
| id / order_no | 主键 / 订单号（唯一） |
| product_id | 商品 ID |
| buyer_id / seller_id | 买家 / 卖家，约束不能相同 |
| product_title / product_price / product_condition / product_cover | 下单时的商品快照 |
| status | `PENDING_SELLER` / `CONFIRMED` / `HANDED_OVER` / `COMPLETED` / `CANCELLED` / `EXPIRED` |
| meet_place / meet_time / buyer_note | 线下面交信息 |
| cancel_reason | 取消或管理员兜底原因 |
| expires_at / accepted_at / handed_over_at / completed_at / cancelled_at | 时间点 |
| version | 乐观并发版本号 |
| active_product_id | 生成列：订单处于待确认/已确认/已面交时等于 `product_id`，否则为 `NULL`；配合唯一索引保证同一商品最多一个活跃订单 |

索引：订单号唯一、活跃商品唯一、买家/卖家加状态和创建时间、状态与过期时间、商品。取消/过期后恢复商品为 `ON_SALE`，完成后为 `SOLD`。

### `order_status_history`

| 字段 | 说明 |
| --- | --- |
| order_id | 订单 ID |
| from_status / to_status | 迁移前后状态 |
| operator_id / operator_role | 操作人及其角色（买家、卖家、管理员、系统） |
| reason | 操作原因 |
| created_at | 时间 |

索引：`(order_id, created_at)`。

### `idempotency_record`

| 字段 | 说明 |
| --- | --- |
| user_id / scope / idempotency_key | 幂等键作用域与唯一组合 |
| request_hash | 请求参数 SHA-256，用于阻止同键不同请求 |
| response_json | 首次处理结果快照 |
| created_at | 时间 |

索引：`UNIQUE(user_id, scope, idempotency_key)`；订单创建必填幂等键，取消/完成/管理员处理可选。

### `notification`

| 字段 | 说明 |
| --- | --- |
| user_id | 接收人 |
| type / title / content | 通知类型、标题和正文 |
| related_type / related_id | 关联对象（当前为订单） |
| read_at | 已读时间，空表示未读 |
| created_at | 时间 |

索引：`(user_id, read_at, created_at)` 与 `(related_type, related_id)`。

### `trade_order_message`

| 字段 | 说明 |
| --- | --- |
| order_id / sender_id | 订单与发送者 |
| content | 订单会话内容，最多 500 字 |
| created_at | 时间 |

索引：`(order_id, created_at)`。订单会话只允许买卖双方访问，管理员仅可查看订单详情。

### `trade_review`

I2 的完成订单互评表，不改变订单状态，也不涉及资金。

| 字段 | 说明 |
| --- | --- |
| id | 主键 |
| order_id | 已完成订单 ID，外键关联 `trade_order` |
| reviewer_id / reviewee_id | 评价人 / 被评价人，均为 `user` 外键，且必须为订单买卖双方 |
| rating | 1–5 星 |
| content | 可选文字评价，最多 500 字 |
| created_at | 评价时间 |

约束/索引：`UNIQUE(order_id, reviewer_id)` 保证一人一单一次；`INDEX(reviewee_id)` 支持信用摘要；`CHECK(rating BETWEEN 1 AND 5)`。只有 `COMPLETED` 订单的买卖双方可以写入；重复评价由服务层返回 `40901`。

### `trade_report`

I3 的举报记录，目标只能是商品或用户。

| 字段 | 说明 |
| --- | --- |
| id | 主键 |
| reporter_id | 举报人，外键 `user` |
| target_type / target_id | `PRODUCT` / `USER` 和目标 ID；目标不存在由服务层返回 404 |
| reason | 举报原因，最多 500 字 |
| status | `OPEN` / `RESOLVED` / `DISMISSED` |
| handle_action / handle_note | 管理员处置动作和说明 |
| handled_by / handled_at | 处理管理员与时间 |
| created_at | 举报时间 |

约束/索引：`UNIQUE(reporter_id, target_type, target_id)` 阻止同一举报人重复举报同一目标；按 `status`、创建时间支持管理端分页。目标存在性由服务层校验，未使用多态外键。

### `admin_audit_log`

管理员操作留痕，仅管理员可查看。

| 字段 | 说明 |
| --- | --- |
| id | 主键 |
| admin_id | 操作管理员，外键 `user` |
| action | 动作，如 `REPORT_TAKE_DOWN_PRODUCT`、`REPORT_DISABLE_USER`、`USER_ENABLE` |
| target_type / target_id | 目标类型和目标 ID |
| detail | 可选说明 |
| created_at | 时间 |

索引：`(created_at)`、`(admin_id, created_at)` 与 `(target_type, target_id)`，支持按时间和目标追溯。

## 种子数据

- `deploy/sql/create-databases.sql`：创建演示库和测试库。
- `deploy/sql/schema.sql`：旧的手工表结构参照；新环境由 `market-server` 的 Flyway V1–V5 建表。
- `deploy/sql/seed-base.sql`：分类、基础敏感词（两个库都执行）。
- `deploy/sql/seed-demo.sql`：演示用户与演示商品（只执行到演示库）。

管理员账号不写死在 SQL 中，由项目一启动时根据环境变量 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 初始化。
