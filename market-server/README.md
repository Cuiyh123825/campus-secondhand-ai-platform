# 项目一：校园二手闲置交易平台（后端）

Spring Boot 3 / Java 17 / MyBatis-Plus / MySQL 8 / Redis / JWT / DFA / Knife4j。

## 当前状态：M1 已完成

已实现：

- 注册/登录/当前用户；JWT + 拦截器 + ThreadLocal 上下文，BCrypt 密码，管理员角色拦截。
- 商品公开分页/分类/关键词/排序、详情、我的发布、发布/修改/上下架/逻辑删除；修改与上下架仅发布者操作。
- 收藏/取消收藏/我的收藏；留言根与子回复扁平化存储，子回复归一化到根留言，批量填充用户昵称。
- DFA 敏感词过滤：启动加载，后台增删/刷新后用 `AtomicReference` 热替换；命中返回 `40001`。
- Redis 缓存商品详情与列表（带版本号、TTL 与抖动），写操作失效；Redis 故障降级查库，可用 `CACHE_ENABLED` 关闭。
- 统一 `{code,message,data}` 响应与全局异常；Knife4j `/doc.html`、`/v3/api-docs`。

## 单元测试

```powershell
mvn test
mvn package -DskipTests
```

当前 42 个 JUnit5 + Mockito 单元测试通过；单元测试不连接 MySQL/Redis。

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

本地 8081 测试实例已完成冒烟：注册/登录与 JWT、商品发布与公开详情、收藏与收藏数、留言树、管理员越权拦截、敏感词增删后的热刷新、列表/详情缓存键；验证后测试数据已清理。详细命令与结果见 [M1 本地验证记录](../docs/m1-verification.md)。

管理员账号由启动时 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 初始化，不写入 SQL。

## 接口与数据

统一响应、错误码、鉴权与端点见 [接口契约](../docs/api-contract.md)；表结构见 [数据库设计](../docs/db-schema.md)。

## 运行环境

依赖 MySQL 8 与 Redis；环境变量见 [环境模板](../deploy/env/market-server.env.example)。演示与测试实例由 `deploy/local` 脚本在本地启动，不需要服务器部署。
