# I1 交易闭环验证记录

日期：2026-12-21。范围：市场端交易/预留/订单会话/通知/管理员兜底，AI 端鉴权与价格建议，以及对应的本地集成测试。交易仍为线下面交，平台不代收资金。

## 实现范围

- `market-server`：新增订单状态机（待卖家确认、已确认、已面交、已完成、取消、过期）、商品 `RESERVED/SOLD` 保护、幂等键、订单会话、站内通知、管理员强制处理、按数据库角色鉴权、基础限流、列表/详情缓存版本竞态修复。
- `ai-assistant`：新增市场 JWT 校验、用户作用域上下文、分钟限流与每日配额、全站共享每日请求上限、`POST /api/ai/price-advice`、确定性价格服务、成色统一映射、输出安全校验与 SSE 心跳。
- `web-client`：新增订单/通知/会话/定价入口，AI 请求携带 Bearer token。
- `api-testing`：新增订单全流程、取消、并发抢占、管理员处理、过期、幂等键和 AI 鉴权/价格建议场景，并补充订单相关清理顺序。

## 本地验证结果

| 项目 | 验证 | 结果 |
| --- | --- | --- |
| 项目一 | `mvn test` | 44 个单元测试通过 |
| 项目二 | `pytest -q tests` | 65 个测试通过（stub/假模型，不连接真实模型） |
| 项目三 | 框架单测 | 9 个通过 |
| 项目三 | 全量本地集成测试 | 45 个通过 |
| 前端 | `npm run test:unit`、`npm run type-check`、`npm run build` | 53 个 Vitest 通过；type-check 与生产构建通过 |
| 市场服务 | 全新测试库启动 | Flyway V1 baseline + V2 trade + V3 FK 迁移成功；种子写入分类、基础敏感词和管理员 |
| 集成链路 | 全新空库后的 API 集成 | 45 个通过 |

全新库验证步骤：停止测试实例、清空 `campus_market_it` 的全部表、清空 Redis DB1、启动市场测试实例让 Flyway 从 V1 到 V3 建表，初始化种子后重启 AI 测试实例，再执行完整 API 集成测试。验证后未保留测试数据。

订单场景覆盖：缺少幂等键、创建到完成、取消释放商品、两个买家同时下单、双方权限、管理员处理、待确认超时、订单会话与通知。AI 场景覆盖：未认证拒绝、JWT 通过、价格样本区间、样本不足回退、模型输出安全与 SSE 行为（细节以 `api-testing/tests/integration/test_order_flow.py` 和 `test_p2_ai.py` 为准）。

## CI 状态

`.github/workflows/ci.yml` 已新增 `integration` job：启动 MySQL 8 与 Redis 7 服务容器、初始化测试库和账号、启动市场/AI/stub 测试实例、执行 API 集成测试并上传日志。该 job 已在本地通过等效的测试链路验证，但尚未在 GitHub Actions 远端产生运行结果；后续以 GitHub Actions 页面为准。

## 明确边界

- 不含在线支付、担保交易、物流、真实短信/推送和完整管理后台页面；管理员兜底目前通过接口提供。
- AI 限流、配额和输出安全只保证当前单实例与测试覆盖范围；真实 DeepSeek 的发布前冒烟仍需在真实模型环境单独执行，不能把 stub 测试当作模型质量结论。
- 测试环境通过 `MARKET_RATE_LIMIT_ENABLED=false`、较短的订单过期时间和较高的 AI 测试配额保证回归稳定；这些不是生产默认值。生产默认要求 Redis/数据库可用、JWT 密钥至少 32 字节且非占位值。
- 尚未提供备份恢复脚本或云主机部署；项目不采用容器化部署，真实云部署未获授权。I2/I3 仍按批准计划继续。
- 没有正式并发吞吐或性能数字；JMeter 仍只作为本地冒烟计划，不能据此宣称性能提升。

关联文档：[接口契约](api-contract.md)、[数据库设计](db-schema.md)、[部署说明](deployment.md)、[项目一 README](../market-server/README.md)、[项目三 README](../api-testing/README.md)。
