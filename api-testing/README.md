# 项目三：Web 与 AI 接口自动化及基础性能测试框架

Python + Pytest + requests + Allure + YAML + JSON Schema + PyMySQL；JMeter 压测计划与本地执行。

## 当前状态：M3 本地实现，I1–I3 已接入集成测试，I4 增加上传/请求追踪与 8 计划压测基线

已实现：

- 多环境 YAML 配置加载、环境变量插值与必填校验；
- `APIClient`（JSON 请求、Bearer token、SSE 流）、`DBClient`（只允许测试库）、JSON Schema 校验、YAML 数据、SSE 解析、脱敏、日志；
- P1 认证/商品/收藏/留言/敏感词管理员用例，响应 Schema 与数据库落库断言；
- P2 文案/导购正常、参数异常、敏感词、模型错误、非法 JSON 重试、超时、无结果、SSE 正常/降级/中途断开用例；
- I1 订单创建/接受/拒绝/取消/面交/完成、过期、管理员兜底、订单会话、通知、幂等键、商品预留与并发约束；AI JWT 鉴权、限流/配额、价格建议正常与降级路径；
- I2 完成订单评价（未完成/非参与者/重复 40901）、信用摘要、AI 议价鉴权、卖家校验、ACCEPT/COUNTER/WALK_AWAY 服务端决策和模板降级路径；
- I3 商品/用户举报、管理员下架/禁用/驳回、重复举报与重复处置冲突、禁用用户旧 token 失效、恢复用户、管理员越权与审计日志；
- I4 上传（未登录/别名/空文件/超限/伪造 MIME/路径穿越/公开读取/商品封面落库）、市场与 AI 的 `X-Request-Id` 回传、AI 文案回填发布页入口；
- Allure 报告、8 个 JMeter 计划、批量压测/测试 Runner、GitHub Actions CI（单测 + MySQL/Redis 集成 + 浏览器 E2E）。

本地集成测试 61 个、框架单元测试 9 个；I1–I4 验证记录见 [I1](../docs/i1-verification.md)、[I2](../docs/i2-verification.md)、[I3](../docs/i3-verification.md)、[I4](../docs/i4-verification.md)；真实模型与 JMeter 实测数字见 [I4 实测基线](../docs/metrics/baseline.md)。集成测试依赖本地服务；GitHub Actions 同时包含不依赖外部服务的单测 job 与 MySQL/Redis 集成 job，后者远端结果以 Actions 页面为准。

## 目录

```text
api-testing/
  config/env.yaml          # default 环境；可用 API_TEST_ENV 选择覆盖环境
  framework/               # config、http_client、sse、db_client、schema、data、redaction
  tests/unit/              # 不连接外部服务的 9 个测试
  tests/integration/       # 需要 P1/P2 test 实例、MySQL、Redis 的 61 个测试
  schemas/                 # P1/P2 响应 JSON Schema
  data/                    # YAML 非法输入、导购查询与 I4 评测数据
  perf/                    # 8 个 JMeter 计划与说明
  scripts/                 # run-tests.ps1、run-jmeter.ps1、run-jmeter-matrix.ps1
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

# I4 的 8 接口 × 5/10/20 线程矩阵（每轮 30 秒）
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-jmeter-matrix.ps1 `
  -ThreadLevels 5,10,20 -Duration 30 -OutRoot 'docs\metrics\artifacts\jmeter'
```

计划与参数说明见 [perf/README.md](perf/README.md)。I4 的 24 轮默认配额基线、6 轮缓存关闭对比和 9 轮 AI 容量补充结果见 [I4 实测基线](../docs/metrics/baseline.md)。这些是单机联合测量，AI 接口使用本地 stub，**不能**写成生产 SLA 或 DeepSeek 模型容量。

## 覆盖要点

- 登录/注册、JWT、`/api/auth/me`；参数校验；
- 商品创建、上下架、详情、列表、我的商品、软删除、归属权限；
- 收藏流水与幂等、留言根/子回复与 `rootId` 归一化、树结构和批量用户信息；
- 管理员敏感词新增/刷新/删除，DFA 对商品与留言的即时拦截；
- JSON Schema 校验与数据库落库断言双验证；
- 项目二文案生成、导购查询、降级、SSE 事件顺序、无结果、敏感词、stub 错误/超时模式；
- DBClient 在连接前拒绝 `campus_market` 等非测试库；用例结束通过 fixture 清理自己创建的数据。

## CI

[GitHub Actions 工作流](../.github/workflows/ci.yml) 现在包含单测和集成两类 job：项目三单测 job 只执行框架单元测试，不连接 MySQL/Redis；`integration` job 在全新的 MySQL 8 + Redis 7 服务容器上启动市场/AI/stub 测试实例并运行 61 个集成测试，随后执行 Playwright E2E（系统 Chrome）并上传 API/E2E 的 Allure 原始结果。集成 job 的 GitHub 远端运行结果以 Actions 页面为准；本地可用 `run-tests.ps1` 等价执行。
