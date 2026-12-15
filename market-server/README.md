# 项目一：校园二手闲置交易平台（后端）

Spring Boot 3 / Java 17 / MyBatis-Plus / MySQL 8 / Redis / JWT / DFA / Knife4j。

## 当前状态：M0 脚手架

- 已提供：统一响应 `Result`、健康检查 `GET /api/health`、配置模板、单元测试、Maven 配置。
- 待实现（M1）：用户注册登录与 JWT 拦截器、商品、收藏、留言、DFA 敏感词、缓存、全局异常、Knife4j 接口完善、集成测试与服务端验收脚本。

## 单元测试（不连接 MySQL/Redis）

```powershell
mvn test
mvn package -DskipTests
```

## 本地运行

本地 MySQL/Redis 已安装在 `D:\python\Project`，先执行 `deploy/local/start-local.ps1`，再使用 `deploy/env/local/market-server-demo.env` 或 `market-server-test.env` 启动应用。环境与端口映射见 [本地环境说明](../deploy/local/README.md)。

## 服务器运行

依赖 MySQL 8 与 Redis；环境变量见 [部署环境模板](../deploy/env/market-server.env.example)。数据库脚本在 [deploy/sql](../deploy/sql/)。
