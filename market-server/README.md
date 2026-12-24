# 项目一：校园二手闲置交易平台（后端）

Spring Boot 3 / Java 17 / MyBatis-Plus / MySQL 8 / Redis / JWT / DFA / Knife4j。

## 当前状态：M1–M5、I1–I3 与 I4 图片上传/请求追踪已实现

已实现：

- 注册/登录/当前用户；JWT + 拦截器 + ThreadLocal 上下文，BCrypt 密码，管理员角色拦截。
- 商品公开分页/分类/关键词/排序、详情、我的发布、发布/修改/上下架/逻辑删除；修改与上下架仅发布者操作。
- 收藏/取消收藏/我的收藏；留言根与子回复扁平化存储，子回复归一化到根留言，批量填充用户昵称。
- DFA 敏感词过滤：启动加载，后台增删/刷新后用 `AtomicReference` 热替换；命中返回 `40001`。
- Redis 缓存商品详情与列表（带版本号、TTL 与抖动），写操作失效；Redis 故障降级查库，可用 `CACHE_ENABLED` 关闭。
- 统一 `{code,message,data}` 响应与全局异常；Knife4j `/doc.html`、`/v3/api-docs`。
- **I1 交易闭环**：商品 `RESERVED/SOLD` 状态保护；订单创建、接受、取消、面交、确认完成与过期；订单会话、站内通知、管理员强制取消/完成接口；`Idempotency-Key` 幂等；JWT 角色按数据库当前值校验；Redis 限流与订单过期任务；Flyway 迁移（V1 baseline、V2 交易表、V3 必要外键）和列表/详情缓存版本竞态修复。
- **I2 评价与信用**：仅 `COMPLETED` 订单的买卖双方可以评价，一人一单一次（数据库唯一约束 + 40901）；买卖双方互评；信用摘要返回平均分、评价数、好评率和完成订单数；Flyway V4 新增 `trade_review` 表和必要外键。评价不会改变订单状态，也不涉及资金。
- **I3 举报与审计**：登录用户可举报商品/用户，管理员可下架商品、禁用/恢复用户或驳回举报；被禁用用户登录和旧 token 立即失效；处置和用户状态变更写入管理员审计日志。Flyway V5 新增 `user.disabled`、`trade_report`、`admin_audit_log`。
- **I4 图片上传与请求追踪**：登录用户可通过 `POST /api/files`（兼容 `/api/files/images`）上传 JPEG/PNG/WebP 图片，单文件不超过 3MB，按内容识别并拒绝伪造 MIME、空文件、超限和带路径文件名；保存为 UUID 文件，公开读取走受控的 `/api/files/{name}`。请求/响应贯穿 `X-Request-Id`，写入日志 MDC；前端失败提示附带请求号。上传文件不写入数据库，也不改变商品业务规则。
- I1–I4 的迁移与测试见 [I1 验证记录](../docs/i1-verification.md)、[I2 验证记录](../docs/i2-verification.md)、[I3 验证记录](../docs/i3-verification.md) 与 [I4 验证记录](../docs/i4-verification.md)。

## 单元测试

```powershell
mvn test
mvn package -DskipTests
```

当前 46 个 JUnit5 + Mockito 单元测试通过；单元测试不连接 MySQL/Redis。启动测试或集成实例时 Flyway 会应用 `src/main/resources/db/migration` 中的迁移。

## 本地运行

先启动本地基础服务：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-local.ps1
powershell -ExecutionPolicy Bypass -File .\deploy\local\status-local.ps1
```

打包后使用测试实例（8081 / `campus_market_it` / Redis DB1）：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-market-server.ps1 -Environment test
```

演示实例使用 `-Environment demo`（8080 / `campus_market` / Redis DB0）。环境与端口映射见 [本地环境说明](../deploy/local/README.md)。

本地 8081 测试实例已完成冒烟：注册/登录与 JWT、商品发布与公开详情、收藏与收藏数、留言树、管理员越权拦截、敏感词增删后的热刷新、列表/详情缓存键；验证后测试数据已清理。M1 历史记录见 [M1 本地验证记录](../docs/m1-verification.md)。I1 订单全链路、并发预约、过期、管理员处理、幂等和 AI 鉴权/价格建议的本地验证见 [I1 验证记录](../docs/i1-verification.md)。

管理员账号由启动时 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 初始化，不写入 SQL。

## 接口与数据

统一响应、错误码、鉴权与端点见 [接口契约](../docs/api-contract.md)；表结构见 [数据库设计](../docs/db-schema.md)。

## 运行环境

依赖 MySQL 8 与 Redis；环境变量见 [环境模板](../deploy/env/market-server.env.example)。演示与测试实例由 `deploy/local` 脚本在本地启动，不需要服务器部署。
