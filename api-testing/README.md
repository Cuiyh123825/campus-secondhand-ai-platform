# 项目三：Web 与 AI 接口自动化及基础性能测试框架

Python + Pytest + requests + Allure + YAML + JSON Schema + PyMySQL；JMeter 压测计划与本地执行。

## 当前状态：M3 本地实现与验证完成

已实现：

- 多环境 YAML 配置加载、环境变量插值与必填校验；
- `APIClient`（JSON 请求、Bearer token、SSE 流）、`DBClient`（只允许测试库）、JSON Schema 校验、YAML 数据、SSE 解析、脱敏、日志；
- P1 认证/商品/收藏/留言/敏感词管理员用例，响应 Schema 与数据库落库断言；
- P2 文案/导购正常、参数异常、敏感词、模型错误、非法 JSON 重试、超时、无结果、SSE 正常/降级/中途断开用例；
- Allure 报告、3 个 JMeter 计划、JMeter/测试 Runner 与 GitHub Actions 单测 CI。

本地集成测试 36 个、框架单元测试 9 个，合计 45 个通过；详情见 [M3 本地验证记录](../docs/m3-verification.md)。集成测试依赖本地服务；GitHub Actions 只运行不依赖外部服务的确定性单测。

## 目录

```text
api-testing/
  config/env.yaml          # default 环境；可用 API_TEST_ENV 选择覆盖环境
  framework/               # config、http_client、sse、db_client、schema、data、redaction
  tests/unit/              # 不连接外部服务的 9 个测试
  tests/integration/       # 需要 P1/P2 test 实例、MySQL、Redis 的 36 个测试
  schemas/                 # P1/P2 响应 JSON Schema
  data/                    # YAML 非法输入与导购查询数据
  perf/                    # 3 个 JMeter 计划与说明
  scripts/                 # run-tests.ps1、run-jmeter.ps1
```

## 运行前提

- Python 3.13 虚拟环境 `api-testing/.venv`，依赖见 `requirements.txt`；
- MySQL 8、Redis 5，以及：
  - 项目一 test 实例：`http://127.0.0.1:8081`，库 `campus_market_it`，Redis DB1；
  - 项目二 test 实例：`http://127.0.0.1:8001`，库 `campus_market_it`，Redis DB1；
  - stub 模型：`http://127.0.0.1:9000`；
- 未提交的本地环境文件 `deploy/env/local/api-testing.env`，模板为 [api-testing.env.example](../deploy/env/api-testing.env.example)。密码、管理员口令只通过该文件注入，不写入仓库。

本地启动方式见 [本地环境说明](../deploy/local/README.md)。

## 运行测试

```powershell
# 仅框架单测（不需要 MySQL/Redis）
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-tests.ps1 -Suite unit

# 集成测试（需要 test 实例、MySQL、Redis、stub）
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-tests.ps1 -Suite integration

# 全部测试并重新生成 Allure 结果
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-tests.ps1 -Suite all

# 生成 Allure 静态报告
allure generate .tmp\allure-results -o .tmp\allure-report --clean
```

Runner 会加载 `deploy/env/local/api-testing.env`，用显式 `-c api-testing/pytest.ini` 运行 pytest，清理上一次 Allure 结果后写入 `.tmp\allure-results`。Allure 结果和报告均在已忽略的 `.tmp` 下。

## JMeter

```powershell
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-jmeter.ps1 -Plan all -Threads 1 -Rampup 1 -Duration 1
```

计划与参数说明见 [perf/README.md](perf/README.md)。本地只做 1 线程冒烟；当前项目不包含服务器压测环境，**不会把本地 spike 写成性能结论**。若后续需要正式性能数据，应单独准备压测环境、数据量与并发方案。

## 覆盖要点

- 登录/注册、JWT、`/api/auth/me`；参数校验；
- 商品创建、上下架、详情、列表、我的商品、软删除、归属权限；
- 收藏流水与幂等、留言根/子回复与 `rootId` 归一化、树结构和批量用户信息；
- 管理员敏感词新增/刷新/删除，DFA 对商品与留言的即时拦截；
- JSON Schema 校验与数据库落库断言双验证；
- 项目二文案生成、导购查询、降级、SSE 事件顺序、无结果、敏感词、stub 错误/超时模式；
- DBClient 在连接前拒绝 `campus_market` 等非测试库；用例结束通过 fixture 清理自己创建的数据。

## CI

[GitHub Actions 工作流](../.github/workflows/ci.yml) 与项目一、项目二的单测一起运行：项目三 job 只执行框架单元测试，不连接 MySQL/Redis。需要本地服务与 test 实例的 36 个集成测试继续由 `run-tests.ps1` 在本地执行。
