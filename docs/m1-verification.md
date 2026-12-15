# M1 项目一本机验证记录

日期：2026-12-15

环境：Windows、JDK 17、Maven 3.9.11、MySQL 8.0.46、Redis 5.0.14.1；项目一测试实例使用端口 8081、测试库 `campus_market_it`、Redis DB1。

## 单元测试

在 `market-server` 目录执行：

```powershell
mvn test
mvn package -DskipTests
```

结果：`Tests run: 42, Failures: 0, Errors: 0, Skipped: 0`，`BUILD SUCCESS`；测试覆盖 JWT、认证、商品、收藏、留言、DFA、缓存、管理员权限等核心 Service 与安全逻辑，不连接 MySQL/Redis。

## 本地启动

启动本地 MySQL/Redis 后执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-market-server.ps1 -Environment test
```

应用在 8081 启动，Hikari 连接池、Tomcat、管理员初始化均正常，`GET /api/health` 返回 `code=0`。

## 接口冒烟

通过本地 8081 测试实例实际验证：

- 注册、登录、`GET /api/auth/me` 与 JWT 上下文。
- 管理员新增敏感词后立即生效：含该词的商品发布被拦截，返回 HTTP 400 / `code=40001`。
- 管理员删除敏感词后立即生效：同样标题的商品可以发布。
- 中文种子敏感词“代考”通过 UTF-8 请求提交时同样被拦截（HTTP 400 / `code=40001`）。
- 公共分类、商品详情、公开列表；发布者发布商品；买家收藏后详情收藏数为 1，收藏列表可查询。
- 根留言与子回复：子回复 `rootId` 归一化到根留言，留言树包含子节点与用户昵称。
- 普通用户访问管理员敏感词接口返回 `code=40300`。
- Redis 中可见 `market:product:list:version` 与列表缓存键；商品删除后详情缓存被清除。
- 冒烟结束后清理测试数据：测试库 `product`、`product_favorite`、`product_message` 为 0，`user` 为 1（管理员），`sensitive_word` 为 8；Redis DB1 已清空。

## 限制

- 这是本机测试实例验证；当前项目不采用服务器部署。
- 未进行正式性能压测，不提供索引/缓存性能提升数字。
- 本记录只覆盖项目一本地验证；项目二、项目三的后续验证分别见 [M2 验证记录](m2-verification.md)、[M3 验证记录](m3-verification.md)。
