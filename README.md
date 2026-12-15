# 校园二手交易平台项目组

面向校园场景的二手闲置交易平台后端，以及围绕它建设的轻量 AI 应用与接口自动化/性能测试框架。

| 目录 | 项目 | 技术栈 | 运行位置 |
| --- | --- | --- | --- |
| [market-server](market-server/README.md) | 项目一：校园二手闲置交易平台（后端） | Spring Boot、MyBatis-Plus、MySQL、Redis、JWT、DFA、JUnit5 + Mockito、Knife4j | 本机开发 / Linux 服务器 |
| [ai-assistant](ai-assistant/README.md) | 项目二：二手交易 AI 智能导购与商品文案助手 | FastAPI、DeepSeek（OpenAI 兼容接口）、PyMySQL、Redis、SSE | 本机开发 / Linux 服务器 |
| [api-testing](api-testing/README.md) | 项目三：Web 与 AI 接口自动化及基础性能测试框架 | Pytest、requests、Allure、YAML、PyMySQL、JSON Schema、JMeter | 本机单测 / 服务器集成执行 |

## 当前状态：M0 本地环境与 M1 项目一后端

- 本地 MySQL 8.0.46、Redis 5.0.14.1、JMeter 5.6.3、Allure 2.32.0 已安装在 `D:\python\Project`，启停脚本、演示库/测试库、最小权限账号和本地环境文件已就绪。
- 项目一（M1）已完成：JWT 登录鉴权、商品分页/搜索/上下架、收藏、扁平化留言、DFA 敏感词热更新、Redis 商品缓存、统一异常与响应、Knife4j、JUnit5 + Mockito。
- 项目一 42 个单元测试通过；本地 8081 测试实例冒烟覆盖认证、商品、收藏、留言树、管理员越权、DFA 增删即时生效与缓存键，验证后已清理测试数据。
- 项目二（M2）、项目三（M3）与服务器正式验收尚未开始；本地模型测试默认使用 stub，真实 DeepSeek 联调与正式验收在服务器环境执行。

## 文档

- [总体架构与验证边界](docs/architecture.md)
- [数据库设计](docs/db-schema.md)
- [接口契约](docs/api-contract.md)
- [部署说明](docs/deployment.md)
- [M1 本地验证记录](docs/m1-verification.md)
- [本地 Windows 基础环境](deploy/local/README.md)

## 本地验证命令

启动本地 MySQL/Redis 后，可进行本地集成验证；仅运行单元测试时不需要启动它们：

```powershell
# 基础服务
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-local.ps1
powershell -ExecutionPolicy Bypass -File .\deploy\local\status-local.ps1
powershell -ExecutionPolicy Bypass -File .\deploy\local\stop-local.ps1

# 项目一单元测试
cd market-server
mvn test

# 项目一本地 test 实例（8081，需先 mvn package -DskipTests）
cd ..
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-market-server.ps1 -Environment test

# 项目二
cd ai-assistant
.\.venv\Scripts\python -m pytest

# 项目三（仅框架层单元测试）
cd api-testing
.\.venv\Scripts\python -m pytest tests/unit
```

## 约束

- 不提交 `.env`、本地环境文件、API Key、数据库密码、`target/`、`.venv/`、`.m2/`。
- 未实际执行的行为（服务器部署、真实模型输出、CI、压测数字）不写成已完成。
