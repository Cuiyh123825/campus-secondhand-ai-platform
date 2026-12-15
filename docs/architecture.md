# 总体架构

## 1. 三个项目的关系

```
调用方 / 测试脚本
   │  HTTP (JSON / SSE)
   ├──────────────► market-server  (项目一, :8080) ──► MySQL :3306 / Redis :6379
   └──────────────► ai-assistant   (项目二, :8000) ──► MySQL :3306 (只读) / Redis :6379
                              │
                              └──────────────► DeepSeek API (OpenAI 兼容)
api-testing (项目三) 同时调用项目一、项目二接口，并读取测试库做落库断言
```

- 项目一负责用户、商品、收藏、留言、敏感词等业务数据与业务规则，是数据源头。
- 项目二不维护商品数据，只读项目一同一数据库中的 `product`、`category`、`sensitive_word`。
- 项目三只操作测试库 `campus_market_it`，通过 HTTP 调接口、用 PyMySQL 做落库断言；压测与集成验收在服务器执行。

## 2. 目录职责

| 路径 | 职责 |
| --- | --- |
| `market-server/` | 项目一 Spring Boot 应用 |
| `ai-assistant/` | 项目二 FastAPI 应用，含测试用 stub 大模型服务 |
| `api-testing/` | 项目三 Pytest 自动化框架、Allure 附件、JMeter 计划与性能脚本 |
| `deploy/sql/` | 库/表结构、基础种子与演示种子 |
| `deploy/env/` | 服务器环境变量样例 |
| `deploy/systemd/` | 应用 systemd 单元模板 |
| `deploy/local/` | Windows 本地 MySQL/Redis 启停、数据库初始化和应用启动脚本 |
| `docs/` | 架构、数据库、接口契约、部署与验收记录 |

## 3. 端口与库

| 服务 | 地址/端口 | 说明 |
| --- | --- | --- |
| market-server | `:8080` | 接口前缀 `/api`，Knife4j `/doc.html` |
| ai-assistant | `:8000` | 接口前缀 `/api/ai`，健康检查 `/health` |
| MySQL | `:3306` | 演示库 `campus_market`，测试库 `campus_market_it` |
| Redis | `:6379` | 项目一缓存（demo DB0 / test DB1）、项目二对话上下文 |
| Mock LLM | 由测试脚本启动 | 仅测试/压测环境使用 |

## 4. 验证边界

- **本机（Windows）**：JDK 17、Maven、Python 3.13 保持原有位置；MySQL 8.0.46、Redis 5.0.14.1、JMeter 5.6.3、Allure 2.32.0 统一安装在 `D:\python\Project`，由 `deploy/local` 脚本启停。可用于本地开发、演示库/测试库集成、stub 模型驱动的接口测试以及 JMeter/Allure 试跑。
- **服务器（Linux）**：安装 JDK 17、MySQL 8、Redis、Python 3.10+、JMeter、Allure；承担正式部署验收、真实 DeepSeek 低并发冒烟、项目三全量用例与性能证据。
- 本地不默认启用 Docker；MySQL 与 Redis 仅监听 `127.0.0.1`，不注册 Windows 服务。
- 真实 DeepSeek Key 只放在未提交的本地环境文件或服务器密钥环境中；本地模型测试默认使用 stub，不依赖 Key。
- 本机与服务器执行记录分开：未在目标环境实际执行的索引、真实缓存行为、模型联调与性能数字，仍标记为“待验证”。

## 5. 设计边界

- 不引入向量数据库、Embedding、本地大模型；项目二采用“规则提取 + 数据库条件检索 + Prompt 拼接”。
- 不做前端、支付、订单、站内聊天。
- 敏感词刷新为单实例内存热替换（项目二按周期从数据库重新加载），不承诺多实例实时一致。
- 缓存只做旁路加速，Redis 故障时降级查库，不影响业务正确性。
