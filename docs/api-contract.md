# 接口契约

## 1. 通用约定

### 响应结构

普通 JSON 接口统一返回：

```json
{
  "code": 0,
  "message": "ok",
  "data": {}
}
```

| code | 含义 |
| --- | --- |
| 0 | 成功 |
| 40000 | 参数校验失败 |
| 40001 | 命中敏感词 |
| 40100 | 未登录或 token 无效 |
| 40300 | 无权限 |
| 40401 | 资源不存在 |
| 40901 | 数据冲突（如用户名已存在、商品状态并发变化） |
| 42900 | 请求过于频繁（市场认证接口，AI 用户或全站每日请求上限） |
| 50000 | 服务内部错误 |
| 50300 | 依赖服务暂不可用（如 AI 服务数据库不可用） |

HTTP 状态码与业务语义一致：参数错误 400、未认证 401、无权限 403、不存在 404、冲突 409、限流 429、内部错误 500、依赖不可用 503。敏感词命中返回 HTTP 400 + code 40001。数据库不可用时返回 503 + code 50300；限流响应携带 `Retry-After`（秒）。

### 分页

`data` 结构：

```json
{
  "records": [],
  "total": 0,
  "page": 1,
  "size": 10
}
```

### 请求追踪

客户端可在请求中携带 `X-Request-Id`（8–64 位，仅允许字母、数字、`.`、`_`、`-`；前端生成 `web-<uuid>`）；不合法或缺失时服务端生成 32 位十六进制 ID，并通过响应头回传同一值。市场后端和 AI 服务都会把该值写入日志/MDC；前端在失败时将“请求号”附在错误提示中，便于按一次请求排查。该标识用于追踪，不是认证或幂等键。

### 认证

受保护接口请求头：`Authorization: Bearer <jwt>`。

JWT 载荷包含 `userId`、`username`、`role`、`exp`；服务端通过拦截器校验签名，并按 `userId` 读取数据库中的当前用户名与角色，不能只依赖旧 token 中的角色。请求上下文中的角色以数据库为准。

市场服务对注册、登录和应用内部分操作做 Redis 限流，超限返回 HTTP 429 + code 42900，并带 `Retry-After`。限流是单实例内的保护，不是分布式全局限流。

## 2. 项目一（market-server，正式 :8080；本地 test :8081）

本地 test 实例使用 `campus_market_it` 与 Redis DB1；管理员账号由启动时 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 初始化。

### 认证

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | 否 | 注册：username、password、nickname |
| POST | `/api/auth/login` | 否 | 登录：username、password，返回 token |
| GET | `/api/auth/me` | 是 | 当前用户信息 |

### 分类

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/categories` | 否 | 分类列表 |

### 商品

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/products` | 否 | 公开分页查询；参数 `page`、`size`、`categoryId`、`keyword`、`sort`（latest / price_asc / price_desc），只返回在售商品 |
| GET | `/api/products/{id}` | 否 | 商品详情；带缓存，返回收藏数 |
| GET | `/api/products/mine` | 是 | 我的发布；参数 `page`、`size`、`status`，支持 `ON_SALE`、`OFF_SHELF`、`RESERVED`、`SOLD` |
| POST | `/api/products` | 是 | 发布：title、description、price、originalPrice、categoryId、condition、coverImage |
| PUT | `/api/products/{id}` | 是，仅发布者 | 修改商品，重新做敏感词校验；`RESERVED`/`SOLD` 时拒绝 |
| PATCH | `/api/products/{id}/status` | 是，仅发布者 | 上下架：`{"status":"ON_SALE"|"OFF_SHELF"}`；`RESERVED`/`SOLD` 时拒绝 |
| DELETE | `/api/products/{id}` | 是，仅发布者 | 逻辑删除；`RESERVED`/`SOLD` 时拒绝 |

商品状态由订单流程维护：创建订单后为 `RESERVED`，完成后为 `SOLD`，取消/过期后恢复 `ON_SALE`。公开列表和公开详情只对 `ON_SALE` 可见。

### 图片上传

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/files`（兼容别名 `/api/files/images`） | 是 | `multipart/form-data`，字段名 `file`；单文件不超过 3MB，按文件内容识别 JPEG/PNG/WebP，拒绝空文件、伪造 MIME、超限和目录穿越文件名；返回 `{url, originalName, contentType, size}` |
| GET | `/api/files/{name}` | 否 | 按随机文件名读取已上传图片；`{name}` 仅允许 32 位十六进制名 + 受支持扩展名，否则 404 |

上传只保存文件到本机 `market.upload.dir`（默认 `uploads`），不写入数据库；返回值中的 `url` 可直接作为商品 `coverImage`。公开读取仍走受控控制器 `/api/files/{name}`，没有暴露裸目录，以避免目录穿越和任意文件读取。上传目录在 `.gitignore` 中排除。

### 收藏

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/products/{id}/favorite` | 是 | 收藏 |
| DELETE | `/api/products/{id}/favorite` | 是 | 取消收藏 |
| GET | `/api/favorites` | 是 | 我的收藏分页 |

### 留言

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/products/{id}/messages` | 否 | 留言树：`roots[].children[]`，批量填充用户昵称（无头像字段）；仅 `ON_SALE` 商品可访问 |
| POST | `/api/products/{id}/messages` | 是 | `content` 必填；回复时传 `rootId`（服务端会归一化到根留言）与可选 `replyToUserId`；仅 `ON_SALE` 商品可访问 |

### 订单与会话

订单是线下面交记录，不包含支付。创建订单时商品必须为 `ON_SALE`，创建后商品变为 `RESERVED`；两位买家并发下单时仅一个成功，另一个返回 409。

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/orders` | 是 | 请求头必须带 `Idempotency-Key`，body：`productId`、可选 `meetPlace`、`meetTime`、`buyerNote`。同一买家/同一键重放返回原订单；同键不同请求返回 409 |
| GET | `/api/orders` | 是 | 我的订单分页；参数 `role=buyer|seller`、`status`、`page`、`size` |
| GET | `/api/orders/{id}` | 是，买卖双方或管理员 | 订单详情：商品快照、买家/卖家、状态、过期时间、`allowedActions`、状态历史 |
| POST | `/api/orders/{id}/accept` | 是，仅卖家 | `PENDING_SELLER` → `CONFIRMED` |
| POST | `/api/orders/{id}/handover` | 是，仅卖家 | `CONFIRMED` → `HANDED_OVER` |
| POST | `/api/orders/{id}/complete` | 是，仅买家 | `HANDED_OVER` → `COMPLETED`，商品变 `SOLD` |
| POST | `/api/orders/{id}/cancel` | 是，买卖双方 | body：`reason`；仅 `PENDING_SELLER`/`CONFIRMED` 可取消，商品恢复 `ON_SALE` |
| GET | `/api/orders/{id}/messages` | 是，买卖双方或管理员 | 订单内分页会话，返回发送者与时间 |
| POST | `/api/orders/{id}/messages` | 是，买卖双方 | body：`content`（最多 500 字），返回创建的消息 |
| GET | `/api/notifications` | 是 | 当前用户的通知分页；参数 `unreadOnly`、`page`、`size` |
| GET | `/api/notifications/unread-count` | 是 | 未读通知数 |
| POST | `/api/notifications/{id}/read` | 是 | 标记单条已读，非本人通知返回 404 |
| POST | `/api/notifications/read-all` | 是 | 标记全部已读 |
| GET | `/api/orders/{id}/reviews` | 是，买卖双方或管理员 | 订单评价列表，返回评价人/被评价人昵称、角色、1–5 星与内容 |
| POST | `/api/orders/{id}/reviews` | 是，仅完成订单的买卖双方 | body：`rating`（1–5）、可选 `content`（最多 500 字）；一人一单一次，重复返回 40901，订单未完成返回 409 |
| GET | `/api/users/{userId}/credit` | 否 | 信用摘要：`reviewCount`、`averageRating`、`positiveCount`、`positiveRate`、`completedOrderCount` |

订单状态：`PENDING_SELLER`、`CONFIRMED`、`HANDED_OVER`、`COMPLETED`、`CANCELLED`、`EXPIRED`。`PENDING_SELLER` 超时自动取消，`CONFIRMED` 超过卖家确认后的时限也会过期；取消/过期会释放商品。管理员处理后通知类型为 `ORDER_ADMIN_RESOLVED`。创建订单必须带 `Idempotency-Key`；取消、完成和管理员处理接口可选支持该请求头。

评价只允许 `COMPLETED` 订单的买家或卖家提交，双方各自可评一次；评价不能修改订单状态，也不改变商品或资金。信用摘要的 `positiveRate` 按 4–5 星评价计算，`completedOrderCount` 不含取消/过期订单。

### 管理端（需要 ADMIN）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/admin/sensitive-words` | 新增敏感词 `{"word": "..."}`，立即刷新内存 DFA |
| DELETE | `/api/admin/sensitive-words/{word}` | 删除敏感词，立即刷新 |
| POST | `/api/admin/sensitive-words/refresh` | 从数据库重新加载词库 |
| POST | `/api/admin/orders/{id}/resolve` | 管理员兜底处理：`{"action":"COMPLETE"|"CANCEL","reason":"..."}`；`COMPLETE` 仅允许已面交订单，`CANCEL` 释放商品；需要 ADMIN，且不能处理自己参与的订单 |
| GET | `/api/admin/reports` | 举报分页；参数 `status=OPEN|RESOLVED|DISMISSED`、`page`、`size` |
| POST | `/api/admin/reports/{id}/resolve` | 处理举报：`{"action":"DISMISS"|"TAKE_DOWN_PRODUCT"|"DISABLE_USER","note":"..."}`；已处理举报再次处理返回 40901 |
| GET | `/api/admin/users` | 用户分页；参数 `keyword`、`page`、`size`，返回禁用状态 |
| POST | `/api/admin/users/{id}/disable` | 禁用用户；body 可选 `{"note":"..."}`。管理员不能禁用自己或其他管理员 |
| POST | `/api/admin/users/{id}/enable` | 恢复用户；body 可选 `{"note":"..."}` |
| GET | `/api/admin/audit-logs` | 管理员审计日志分页；参数 `page`、`size` |

### 举报与用户处置

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/reports` | 是 | body：`targetType=PRODUCT|USER`、`targetId`、`reason`（最多 500 字）。用户不能举报自己；同一举报人对同一目标只能存在一条举报，重复返回 40901 |

管理员执行 `TAKE_DOWN_PRODUCT` 时商品必须仍为 `ON_SALE`，成功后变为 `OFF_SHELF` 并失效相关缓存；`DISABLE_USER` 会立即阻止该用户登录和旧 token 继续访问。禁用/恢复用户、举报处置都会写入审计日志。商品举报与用户举报的公开描述不暴露举报人身份。

### 文档

- Knife4j：`/doc.html`
- OpenAPI JSON：`/v3/api-docs`

## 3. 项目二（ai-assistant，:8000）

普通接口响应同样使用 `{code, message, data}`；流式接口使用 `text/event-stream`。除 `/health` 外，所有 AI 接口都需要 `Authorization: Bearer <市场 JWT>`；服务只从签名后的 `userId` 取身份，不接受请求体里的用户字段。按用户限流与每日配额为默认 30 次/分钟、300 次/日；全站所有用户另有共享的每日请求上限（默认 2000），并与每请求 `max_tokens` 上限共同约束模型调用量。超限返回 HTTP 429 + code 42900 和 `Retry-After`。

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/health` | 否 | 健康检查 |
| POST | `/api/ai/copywriting` | 是 | 商品文案生成（JSON） |
| POST | `/api/ai/price-advice` | 是 | 买家价格建议（JSON，确定性价格 + 模型解释） |
| POST | `/api/ai/negotiate` | 是 | 卖家议价助手（服务端决定决策与边界，模型只生成话术） |
| POST | `/api/ai/guide` | 是 | 智能导购（`stream` 默认 true） |

### 文案生成请求/响应

请求：

```json
{
  "name": "山地自行车",
  "condition": "LIKE_NEW",
  "purchasePrice": 1200,
  "categoryId": 4,
  "keywords": "变速、有轻微使用痕迹"
}
```

响应 `data`：

```json
{
  "title": "...",
  "description": "...",
  "suggestedPriceMin": 600,
  "suggestedPriceMax": 900,
  "degraded": false
}
```

`degraded=true` 表示价格样本不足、模型调用失败或模型 JSON 解析失败；此时仍返回可用的标题、描述和价格区间。

### 价格建议请求/响应

请求：

```json
{
  "categoryId": 4,
  "condition": "LIKE_NEW",
  "title": "山地自行车",
  "description": "校内代步，支持面交",
  "purchasePrice": 200
}
```

响应 `data`：

```json
{
  "low": 150,
  "mid": 200,
  "high": 260,
  "currency": "CNY",
  "scope": "SAME_CONDITION",
  "sampleCount": 3,
  "confidence": 0.5,
  "basis": "同分类同成色在售样本，P25/P50/P75",
  "degraded": false,
  "explanation": "参考价约 150-260 元，中位价约 200 元……",
  "fallbackReason": null
}
```

`scope` 依次为 `SAME_CONDITION`、`CATEGORY`、`ALL`；不足 3 个样本时使用 `FALLBACK`（`purchasePrice` × 成色系数）。没有入手价且无样本时 `low/mid/high` 为 `null`，并给出 `fallbackReason`。模型只解释服务端计算出的区间，不得修改或编造价格。

### 议价请求/响应

请求（只有商品发布者可用；商品必须为在售）：

```json
{
  "productId": 1,
  "offer": 150,
  "buyerMessage": "能便宜一点吗？"
}
```

响应 `data`：

```json
{
  "productId": 1,
  "title": "山地自行车",
  "listingPrice": 200,
  "offer": 150,
  "action": "COUNTER",
  "floorPrice": 160,
  "targetPrice": 200,
  "counterPrice": 200,
  "currency": "CNY",
  "scope": "SAME_CONDITION",
  "sampleCount": 3,
  "confidence": 0.5,
  "degraded": false,
  "message": "……可复制给买家的回复……",
  "fallbackReason": null
}
```

`action` 由服务端规则固定：报价不低于目标价时 `ACCEPT`，介于保底价与目标价之间时 `COUNTER`（`counterPrice` 为目标价），低于保底价时 `WALK_AWAY`。`floorPrice = min(listingPrice, 参考低价或 0.8×标价)`，`targetPrice = min(listingPrice, max(floorPrice, 参考中位价或标价))`。模型只生成可复制话术，不能改变决策、价格或商品；议价不落库、不自动发送、不修改订单。报价与商品/卖家校验失败时返回 400/403/404/409。

### 导购请求

```json
{
  "question": "500以内九成新自行车",
  "conversationId": null,
  "stream": true
}
```

非流式响应 `data`：

```json
{
  "conversationId": "uuid",
  "answer": "...",
  "products": [
    {"id": 1, "title": "...", "price": 350, "condition": "LIKE_NEW", "categoryName": "运动户外"}
  ],
  "degraded": false
}
```

`degraded=true` 表示没有匹配商品、模型调用失败或模型回答为空；无匹配商品时不会调用模型。同一 `conversationId` 的追问会合并最近对话中的预算、成色、分类和关键词，当前问题中的显式条件优先；切换分类时丢弃旧分类关键词。关键词未命中但放宽关键词后找到商品时，`answer`/SSE `delta` 会包含“没有找到同时匹配全部关键词的商品，已放宽关键词展示相关结果。”的提示；放宽只移除关键词，预算、成色和分类条件保持不变。

### SSE 事件

`Content-Type: text/event-stream; charset=utf-8`

```
event: meta
data: {"conversationId":"uuid","products":[...],"degraded":false}

event: delta
data: {"text":"..."}

event: done
data: {"conversationId":"uuid","finishReason":"stop","degraded":false}
```

- `meta` 总是在最前面，商品卡片来自数据库查询结果。
- 流式响应会定期发送注释心跳（`: heartbeat`），用于保持连接；不改变事件顺序。
- 上游在首字前失败时发送 `event: fallback`，data 含 `message` 与 `products`，随后发送 `done`。
- 流中途失败发送 `event: error`，data 含 `message`，随后发送 `done`。
- `done` 的 `finishReason` 取值为 `stop`（正常结束）、`fallback`（首字前降级）或 `error`（已输出后失败）。
- 模型输出经敏感词过滤后下发，命中的词替换为 `***`。
- 敏感词输入在建立 SSE 之前以 HTTP 400 + code 40001 拒绝。
