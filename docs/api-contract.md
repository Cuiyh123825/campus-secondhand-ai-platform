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
| 40901 | 数据冲突（如用户名已存在） |
| 50000 | 服务器内部错误 |
| 50300 | 依赖服务暂不可用（如 AI 服务数据库不可用） |

HTTP 状态码与业务语义一致：参数错误 400、未认证 401、无权限 403、不存在 404、冲突 409、内部错误 500、依赖不可用 503。敏感词命中返回 HTTP 400 + code 40001。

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

### 认证

受保护接口请求头：`Authorization: Bearer <jwt>`。

JWT 载荷包含 `userId`、`username`、`role`、`exp`；服务端通过拦截器校验并写入当前请求的用户上下文。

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
| GET | `/api/products/mine` | 是 | 我的发布；参数 `page`、`size`、`status` |
| POST | `/api/products` | 是 | 发布：title、description、price、originalPrice、categoryId、condition、coverImage |
| PUT | `/api/products/{id}` | 是，仅发布者 | 修改商品，重新做敏感词校验 |
| PATCH | `/api/products/{id}/status` | 是，仅发布者 | 上下架：`{"status":"ON_SALE"|"OFF_SHELF"}` |
| DELETE | `/api/products/{id}` | 是，仅发布者 | 逻辑删除 |

### 收藏

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/products/{id}/favorite` | 是 | 收藏 |
| DELETE | `/api/products/{id}/favorite` | 是 | 取消收藏 |
| GET | `/api/favorites` | 是 | 我的收藏分页 |

### 留言

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/products/{id}/messages` | 否 | 留言树：`roots[].children[]`，批量填充用户昵称（无头像字段） |
| POST | `/api/products/{id}/messages` | 是 | `content` 必填；回复时传 `rootId`（服务端会归一化到根留言）与可选 `replyToUserId` |

### 管理端（需要 ADMIN）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/admin/sensitive-words` | 新增敏感词 `{"word": "..."}`，立即刷新内存 DFA |
| DELETE | `/api/admin/sensitive-words/{word}` | 删除敏感词，立即刷新 |
| POST | `/api/admin/sensitive-words/refresh` | 从数据库重新加载词库 |

### 文档

- Knife4j：`/doc.html`
- OpenAPI JSON：`/v3/api-docs`

## 3. 项目二（ai-assistant，:8000）

普通接口响应同样使用 `{code, message, data}`；流式接口使用 `text/event-stream`。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 健康检查 |
| POST | `/api/ai/copywriting` | 商品文案生成（JSON） |
| POST | `/api/ai/guide` | 智能导购（`stream` 默认 true） |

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

`degraded=true` 表示没有匹配商品、模型调用失败或模型回答为空；无匹配商品时不会调用模型。

### SSE 事件

`Content-Type: text/event-stream; charset=utf-8`

```
event: meta
data: {"conversationId":"uuid","products":[...],"degraded":false}

event: delta
data: {"text":"..."}

event: done
data: {"conversationId":"uuid","finishReason":"stop"}
```

- `meta` 总是在最前面，商品卡片来自数据库查询结果。
- 上游在首字前失败时发送 `event: fallback`，data 含 `message` 与 `products`，随后发送 `done`。
- 流中途失败发送 `event: error`，data 含 `message`，随后发送 `done`。
- `done` 的 `finishReason` 取值为 `stop`（正常结束）、`fallback`（首字前降级）或 `error`（已输出后失败）。
- 模型输出经敏感词过滤后下发，命中的词替换为 `***`。
- 敏感词输入在建立 SSE 之前以 HTTP 400 + code 40001 拒绝。
