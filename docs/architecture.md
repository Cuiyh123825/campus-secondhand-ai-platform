# 总体架构

## 1. 三个项目与可视化前端的关系

```
调用方 / 测试脚本                  可视化前端 web-client（Vue 3，:5173 / GitHub Pages）
   │  HTTP (JSON / SSE)                 │  Vite 代理 / 静态首页与项目总览
   ├──────────────► market-server (项目一, :8080) ──► MySQL :3306 / Redis :6379
   └──────────────► ai-assistant  (项目二, :8000) ──► MySQL :3306 (只读) / Redis :6379
                              │
                              └──────────────► DeepSeek API (OpenAI 兼容)
api-testing (项目三) 同时调用项目一、项目二接口，并读取测试库做落库断言
```

- 项目一负责用户、商品、收藏、留言、敏感词，以及 I1 的交易订单、订单状态历史、订单会话、站内通知、幂等记录和管理员兜底，并新增 I2 的完成订单评价与信用摘要；它是这些业务数据与规则的数据源头。
- 项目二不维护商品数据，只读项目一同一数据库中的 `product`、`category`、`sensitive_word`，并提供文案生成、规则导购、买家侧价格建议和卖家议价助手；导航把项目一 JWT 转发给项目二，项目二只信任签名中的 `userId`。
- 项目三只操作测试库 `campus_market_it`，通过 HTTP 调接口、用 PyMySQL 做落库断言；本地集成测试在本机执行，GitHub Actions 同时保留确定性单测 job 和 MySQL/Redis 集成 job。
- `web-client` 是三个项目之上的统一展示层：本地模式通过 Vite 代理调用项目一、项目二，完整实现市集、登录、发布、收藏、留言、订单、通知、评价、AI 议价、导购、文案与价格建议；GitHub Pages 模式只提供使用演示数据的首页和项目总览，不托管后端服务。

## 2. 目录职责

| 路径 | 职责 |
| --- | --- |
| `market-server/` | 项目一 Spring Boot 应用 |
| `ai-assistant/` | 项目二 FastAPI 应用，含测试用 stub 大模型服务 |
| `api-testing/` | 项目三 Pytest 自动化框架、Allure 附件、JMeter 计划与性能脚本 |
| `web-client/` | Vue 3 + Vite 可视化体验站（本地联调与 GitHub Pages 静态展示） |
| `deploy/sql/` | 库/表结构、基础种子与演示种子 |
| `deploy/env/` | 环境变量样例 |
| `deploy/systemd/` | systemd 部署模板（历史/可选，不在当前验收范围） |
| `deploy/local/` | Windows 本地 MySQL/Redis 启停、数据库初始化和应用启动脚本 |
| `docs/` | 架构、数据库、接口契约、部署与验收记录 |

## 3. 端口与库

| 服务 | 地址/端口 | 说明 |
| --- | --- | --- |
| market-server | `:8080`（demo）/ `:8081`（test） | 接口前缀 `/api`，Knife4j `/doc.html` |
| ai-assistant | `:8000`（demo）/ `:8001`（test） | 接口前缀 `/api/ai`，健康检查 `/health` |
| MySQL | `:3306` | 演示库 `campus_market`，测试库 `campus_market_it` |
| Redis | `:6379` | 项目一商品缓存（demo DB0 / test DB1）、项目二对话上下文与 AI 限流（demo DB0 / test DB1）、项目一限流键与本地回退 |
| Mock LLM | `:9000` | 仅本地/测试压测环境使用 |
| web-client | `:5173`（dev）/ GitHub Pages | Vue 3 展示层；开发时由 Vite 代理到 8080/8000 |

## 4. 验证边界

- **本机（Windows）**：JDK 17、Maven、Python 3.13 保持原有位置；MySQL 8.0.46、Redis 5.0.14.1、JMeter 5.6.3、Allure 2.32.0 统一安装在 `D:\python\Project`，由 `deploy/local` 脚本启停；Node 22 用于前端。承担本地演示、演示库/测试库集成、真实 DeepSeek 冒烟、项目三全量用例、Allure/JMeter 验证与 `web-client` 开发联调。
- **GitHub**：托管单个公开仓库的源码、README、GitHub Actions 单测 + MySQL/Redis 集成 CI 与静态前端 GitHub Pages；不提供 Spring Boot/FastAPI 的在线运行环境。项目三没有常驻服务，运行指测试执行和报告生成；集成 job 的远端结果以 Actions 页面为准。
- 本机不采用容器化部署；MySQL 与 Redis 仅监听 `127.0.0.1`，不注册 Windows 服务。
- 真实 DeepSeek Key 只放在未提交的本地环境文件 `deploy/env/local/ai-assistant-demo.env`；单元测试和集成测试默认使用 stub。
- 本地验证与 GitHub CI 记录分开：CI 覆盖三个项目的确定性单测，另有 MySQL/Redis 集成 job；未实际远程执行的集成结果、真实模型或正式性能数据仍标记为未验证。

## 5. 项目二请求链路

1. 敏感词输入校验：命中则普通 JSON 接口返回 400/40001；导购在建立 SSE 之前拒绝。
2. 文案生成：校验分类 → 查询同分类/同成色价格样本（不足时逐级放宽）→ 构造 JSON Prompt → 调用模型 → 解析并限制价格区间；失败时重试一次，仍失败返回模板降级。
3. 导购：规则提取预算、成色、分类和关键词 → 查询最多 10 条在售商品 → 无结果时先放宽关键词 → 无结果不调用模型；有结果时读取 Redis 上下文并拼接候选商品摘要 → 模型流式生成。
4. 价格建议：后端先调用确定性 `resolve_price_reference` 计算参考区间；模型只解释数值，不参与定价。无样本时返回 `FALLBACK` 和空区间，或按用户入手价与成色系数估算；模型解释失败、超时或未通过价格/敏感词校验时使用同样数值的模板解释。价格接口与文案/导购一样需要 JWT，并按 `userId` 做 Redis 限流和每日配额。
5. 输出治理：模型输出经过流式敏感词过滤后以 `delta` 下发；上下文只保存完整回答；首字前失败转 `fallback`，已输出后失败转 `error`。
6. 议价（I2）：服务端先校验商品归属和状态，再用参考价计算保底价/目标价并决定 `ACCEPT`/`COUNTER`/`WALK_AWAY`；模型只生成话术，不能改变决策和价格，议价不落库、不自动发送。
7. MySQL 是项目二启动与查询的必需依赖；Redis 不可用时对话上下文和限流按“增强降级/放行”处理，模型服务失败分别回退模板或错误事件。

## 6. 设计边界

- 不引入向量数据库、Embedding、本地大模型；项目二采用“规则提取 + 数据库条件检索 + Prompt 拼接”。
- `web-client` 只做展示与操作入口，不接在线支付；I1 已提供订单、站内通知和订单维度的会话，I2 增加卖家议价面板与完成订单评价/信用入口，I3 增加管理员举报处置、用户禁用和审计日志页面，I4 接入后端图片上传、AI 文案回填发布表单和 X-Request-Id 错误展示。前端不新增业务规则。
- 交易只记录线下面交和状态流转，不接在线支付、担保交易或资金托管；商品归属校验、唯一活跃订单、状态机与管理员兜底构成主要约束。
- GitHub Pages 只托管静态前端，展示首页与项目总览；不代理项目一/项目二，也不把本地 env、Key 或构建缓存提交进仓库。
- 敏感词刷新为单实例内存热替换（项目二按周期从数据库重新加载），不承诺多实例实时一致。
- 缓存只做旁路加速，Redis 故障时降级查库，不影响业务正确性。

## 7. 前端展示层

1. 本地启动 `web-client` dev server（5173），Vite 将 `/api` 代理到项目一 8080，将 `/ai-api` 和 `/ai-health` 代理到项目二 8000。
2. 展示层使用项目一 JWT 登录与商品/收藏/留言/订单/通知/评价接口，使用项目二文案生成、价格建议、卖家议价和 SSE 导购接口；401 时清理本地 token 并回到登录页。
3. 静态 showcase 模式使用 `VITE_SHOWCASE=1` 构建，hash 路由只保留首页与项目总览，使用演示数据，不发起 API 请求。
4. 视觉层采用白底、近黑正文、单一深绿主色的编辑型设计，使用系统字体、细分割线、表格化入口和统一占位/状态样式；不使用渐变、发光、悬浮卡片或装饰性英文眉标。
5. 当前页面截图见 `docs/ui-screenshots.md`，历史 M5 截图与验证见 `docs/m5-visualization.md`，前端使用说明见 `web-client/README.md`。

## 8. 当前实现状态

- M0 本地工具与数据库环境、M1 项目一、M2 项目二、M3 项目三接口自动化与 JMeter 本地冒烟已完成；验证记录分别见 `docs/m1-verification.md`、`docs/m2-verification.md`、`docs/m3-verification.md`。
- M4 改为本地完整运行与 GitHub 发布：当前不采用服务器部署，真实 DeepSeek 冒烟与 GitHub CI 结果记录见 `docs/m4-local-verification.md`。
- M5 增加统一可视化体验站：本地前端、29 个 Vitest、type-check 与两种构建已验证；GitHub Pages 已启用（Source=GitHub Actions），推送后由 Pages 工作流自动部署。记录见 `docs/m5-visualization.md`。
- I1 增加交易订单、订单会话、站内通知、管理员兜底、AI 鉴权和价格建议，并补充 MySQL/Redis 集成测试与前端订单/通知/定价入口；测试实现与本地结果见 `docs/i1-verification.md`。当前 CI 为四个单测/构建 job 加一个 `integration` job；trade 不含支付。
- I2 本轮计划能力增加 AI 卖家议价助手、完成订单评价/信用及对应前端面板，并为导购加入多轮结构化偏好合并、关键词放宽提示与候选商品事实校验场景；本地验证为项目一 46、项目二 82、项目三集成 52 + 单测 9、前端 61，另有 Playwright E2E 1 个用例通过（系统 Chrome，真实服务），记录见 `docs/i2-verification.md`。E2E 发现并修复订单详情路由缺少 `props: true` 的缺陷；真实云部署仍需用户提供环境。
- I3 新增商品/用户举报、管理员处置（下架商品/禁用用户/驳回）、用户禁用即时生效、管理员审计日志与管理员前端；Flyway V5 已增量应用，API 集成扩展到 52 个测试；本机新增 MySQL 手动备份/恢复脚本。当前本地验证为项目一 46 单测、项目二 82、项目三 52 集成 + 9 单测、前端 61；全新空库经 Flyway V1–V5 后 52 个集成测试通过，记录见 `docs/i3-verification.md`。项目不采用容器化部署；自动备份调度、异地复制、加密、保留策略及真实云部署未开始。
- I4 在现有三项目上增量增加商品图片上传（`/api/files`，并兼容 `/api/files/images`）、AI 文案结果回填发布表单、前端/后端 X-Request-Id 贯穿与错误提示；补齐上传边界测试、真实 DeepSeek 评测、8 接口 × 5/10/20 线程 JMeter 基线、缓存开关对比、AI 容量补充、Allure 合并 E2E 与 CI E2E 配置。当前测试为项目一 46、项目二 82、项目三 70（61 集成 + 9 框架）、前端 62、Playwright E2E 1、Allure 71；提交 `9ddfe` 已通过 [CI run 51507683967](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683967) 的 5 个 job 与 [Pages run 51507683925](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683925)；完整实测数字和复现方法见 `docs/metrics/baseline.md`，验证明细见 `docs/i4-verification.md`。
- 本机验证与 GitHub Actions CI 分工明确；本地 JMeter 数字是本机热缓存/测试数据下的基线，不代表生产量级或独立压测结果。
