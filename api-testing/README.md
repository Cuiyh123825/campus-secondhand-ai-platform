# 项目三：Web 与 AI 接口自动化及基础性能测试框架

Python + Pytest + requests + Allure + YAML + JSON Schema + PyMySQL；JMeter 压测计划与服务端执行。

## 当前状态：M0 脚手架

- 已提供：多环境 YAML 配置加载器、配置单元测试、依赖清单。
- 待实现（M3）：APIClient/DBClient/日志、conftest fixture、YAML 数据驱动、Schema 与落库断言、P1/P2 接口用例、AI 异常与 SSE 专项、Allure 报告、JMeter 计划、压测脚本与 CI 模板。

## 单元测试（不连接 MySQL/Redis/服务端）

```powershell
.\.venv\Scripts\python -m pytest tests/unit
```

本地集成环境与测试实例映射见 [本地环境说明](../deploy/local/README.md)。

## 配置

- `config/env.yaml`：默认环境为 `default`，可用 `API_TEST_ENV` 选择覆盖环境（如 `server`）。
- 支持 `${VAR}` 与 `${VAR:-default}` 环境变量插值；数据库密码只通过环境变量注入，不写入仓库。
- 服务器端全量用例只操作测试库 `campus_market_it`，不触碰演示库 `campus_market`。
