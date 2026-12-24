# 校园二手交易平台项目组

[![CI](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/workflows/ci.yml)
[![Pages](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/workflows/pages.yml/badge.svg?branch=main)](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/workflows/pages.yml)

面向校园场景的二手闲置交易平台后端，以及围绕它建设的轻量 AI 应用、接口自动化/性能测试框架和统一可视化体验站。

| 目录 | 项目 | 技术栈 | 运行位置 |
| --- | --- | --- | --- |
| [market-server](market-server/README.md) | 项目一：校园二手闲置交易平台（后端） | Spring Boot、MyBatis-Plus、MySQL、Redis、JWT、DFA、JUnit5 + Mockito、Knife4j | 本地演示 / GitHub 托管 |
| [ai-assistant](ai-assistant/README.md) | 项目二：二手交易 AI 智能导购与商品文案助手 | FastAPI、DeepSeek（OpenAI 兼容接口）、PyMySQL、Redis、SSE | 本地演示 / GitHub 托管 |
| [api-testing](api-testing/README.md) | 项目三：Web 与 AI 接口自动化及基础性能测试框架 | Pytest、requests、Allure、YAML、PyMySQL、JSON Schema、JMeter | 本地测试 / GitHub CI |
| [web-client](web-client/README.md) | 可视化体验站（前端展示层） | Vue 3、Vite、TypeScript、Pinia、Vue Router、Vitest | 本地 demo / GitHub Pages |

## 仓库与项目链接

- GitHub 仓库：<https://github.com/Cuiyh123825/campus-secondhand-ai-platform>
- 可视化体验站（GitHub Pages）：<https://cuiyh123825.github.io/campus-secondhand-ai-platform/>
- 项目一：<https://github.com/Cuiyh123825/campus-secondhand-ai-platform/tree/main/market-server>
- 项目二：<https://github.com/Cuiyh123825/campus-secondhand-ai-platform/tree/main/ai-assistant>
- 项目三：<https://github.com/Cuiyh123825/campus-secondhand-ai-platform/tree/main/api-testing>
- 前端源码：<https://github.com/Cuiyh123825/campus-secondhand-ai-platform/tree/main/web-client>

## 当前状态：M0-M5 完成，I1/I2 迭代完成，I3 本机运营与部署准备完成，I4 功能、实测与远端 CI 完成

- 本地 MySQL 8.0.46、Redis 5.0.14.1、JMeter 5.6.3、Allure 2.32.0 已安装在 `D:\python\Project`，启停脚本、演示库/测试库、最小权限账号和本地环境文件已就绪。
- 项目一（M1）已完成：JWT 登录鉴权、商品分页/搜索/上下架、收藏、扁平化留言、DFA 敏感词热更新、Redis 商品缓存、统一异常与响应、Knife4j、JUnit5 + Mockito；42 个单元测试通过，本地 8081 测试实例冒烟通过，验证后已清理测试数据。
- 项目二（M2）已完成：AI 商品文案生成、基于规则提取与数据库条件检索的轻量导购、SSE 流式输出、Redis 对话上下文、敏感词输入拦截与流式输出过滤、模型失败降级、stub 模型与 41 个单元测试；本地 8000/8001 实例已联调，验证后已清理 Redis 上下文并停止应用实例。
- 项目三（M3）已完成：Pytest 接口自动化、JSON Schema 与数据库落库断言、AI 文案/导购异常与 SSE 专项测试、Allure 报告、JMeter 计划和 GitHub Actions 单测 CI；本地 45 个测试通过（框架单测 9、集成 36），JMeter 已用 1 线程冒烟通过。
- M4 本地验证：项目一 42、项目二 41、项目三 45 个自动化测试通过；demo 8080/8000 可访问，真实 DeepSeek 文案、导购非流式与 SSE 冒烟通过；本地真实模型结果见 [M4 本地验证记录](docs/m4-local-verification.md)。GitHub Actions 首次运行（[run 49506204843](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/49506204843)，当时三个 job）全部通过；当前 CI 已扩展为四个单测/构建 job 加一个 MySQL/Redis `integration` job。
- M5 可视化体验站：已完成 Vue 3 + Vite + TypeScript 统一前端，覆盖市集筛选/详情、登录注册、发布/编辑/下架、收藏、留言树、AI 导购 SSE、AI 文案、项目总览；2026-12-15 完成全部页面的去 AI 化视觉改版，统一为白底、近黑正文、深绿主色的编辑型界面。29 个 Vitest 用例、`type-check`、两种构建与无头浏览器截图检查全部通过，联调记录与截图见 [M5 可视化验证记录](docs/m5-visualization.md)。GitHub Pages 已启用（Build and deployment / Source = GitHub Actions）并完成首次线上验证（[run 49517919917](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/49517919917)）；视觉改版后 CI run [49523726928](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/49523726928) 与 Pages run [49523727141](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/49523727141) 全部通过，线上站点已是新视觉。`.github/workflows/pages.yml` 会在推送 `main` 后自动构建并部署。
- I1（2026-12）：项目一新增商品预留/订单状态机/面交确认/取消与过期/管理员兜底、订单会话、站内通知、幂等键、限流和按数据库角色鉴权；项目二新增 JWT 鉴权、用户隔离上下文、限流配额、价格建议和输出安全校验；前端新增订单、通知、订单会话与定价入口。I1 完成时本地验证：项目一 44、项目二 65、项目三集成 45 + 框架单测 9、前端 53 个测试通过；全新空库经 Flyway V1+V2+V3 后 API 集成 45 通过。CI 已新增 MySQL/Redis 集成 job，远端运行结果以 GitHub Actions 页面为准。交易只支持线下面交与状态记录，不含在线支付/担保交易。
- I2（2026-12，本轮计划内完成）：新增 AI 卖家议价助手与已成交订单的双端互评、信用摘要；前端新增卖家议价面板和订单详情评价面板。议价边界与 ACCEPT/COUNTER/WALK_AWAY 由服务端固定，模型只生成话术，不自动发送、不落库；评价仅对完成订单开放，一人一单一次。当前验证：项目一 46、项目二 82、项目三集成 52 + 框架单测 9、前端 61 个测试通过；全新空库经 Flyway V1–V5 后 52 个集成测试通过。AI 导购已加入多轮偏好合并（预算/成色/分类/关键词）、关键词放宽提示和候选商品事实校验场景。CI 集成 job 已扩展到 52 个集成测试，远端结果仍以 Actions 页面为准。Playwright E2E 已用本机 Chrome 走通发布→下单→接单→会话→交付→确认→评价→通知（1 passed，本地执行），并修复了 `/orders/:id` 路由未传 props 导致订单详情编号无效的问题，记录见 [I2 验证记录](docs/i2-verification.md)。
- I3（2026-12，本轮本机范围完成）：新增商品/用户举报、管理员处置（下架商品/禁用用户/驳回）、用户禁用即时生效、管理员审计日志和前端管理员运营页（举报队列、用户管理、审计日志）；补充本机 MySQL 手动备份/恢复脚本，并在临时库验证备份后修改再恢复可回到备份时刻。当前验证：项目一 46、项目二 82、项目三 52 集成 + 9 框架单测、前端 61 通过；全新空库经 Flyway V1–V5 后 52 个集成测试通过，记录见 [I3 验证记录](docs/i3-verification.md)。部署路线不采用容器化，I3 范围限定为本机原生运维；自动备份调度、异地复制、加密、保留策略和真实云部署尚未开始。
- 首页界面截图（2026-12-22）：展示台由四张扩为七张当前页面截图，新增订单详情/沟通/评价、通知中心和管理员工作台；商品列表、商品详情、AI 导购和 AI 文案四张旧图同步替换。61 个 Vitest、`type-check` 和 `build:pages` 通过，七张图均在本地 showcase 预览加载成功；记录见 [首页界面截图更新记录](docs/ui-screenshots.md)。
- I4（2026-12，功能与本地实测基线完成）：新增商品图片上传（内容嗅探、3MB 限制、UUID 文件、空文件/伪造 MIME/超限/目录穿越防护）、AI 文案结果回填发布表单、市场与 AI 的 `X-Request-Id` 贯穿及前端错误提示展示。补齐真实 DeepSeek 导购/文案评测（30 导购 + 10 复跑 + 20 文案）、8 接口 × 5/10/20 线程 JMeter 基线（24 轮）、缓存开关对比（6 轮）、AI 容量补充（9 轮）和 Playwright E2E 的 Allure 集成。当前本地验证：项目一 46、项目二 82、项目三 70（61 集成 + 9 框架）、前端 62、Playwright E2E 1、Allure 71；I4 提交已由 [CI run 51507683967](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683967) 全部 5 个 job 通过，[Pages run 51507683925](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683925) 已部署并线上核对 260 项测试、70 项 API 测试；完整数字与复现命令见 [I4 实测基线](docs/metrics/baseline.md)，范围与边界见 [I4 验证记录](docs/i4-verification.md)。

## 文档

- [总体架构与验证边界](docs/architecture.md)
- [数据库设计](docs/db-schema.md)
- [接口契约](docs/api-contract.md)
- [部署说明](docs/deployment.md)
- [M1 本地验证记录](docs/m1-verification.md)
- [M2 本地验证记录](docs/m2-verification.md)
- [M3 本地验证记录](docs/m3-verification.md)
- [M4 本地验证与 GitHub 发布记录](docs/m4-local-verification.md)
- [M5 可视化体验站验证记录](docs/m5-visualization.md)
- [首页界面截图更新记录](docs/ui-screenshots.md)
- [I1 交易闭环验证记录](docs/i1-verification.md)
- [I2 信任、议价与评价验证记录](docs/i2-verification.md)
- [I3 举报、处置、审计与备份恢复验证记录](docs/i3-verification.md)
- [I4 商品上传、文案回填与请求追踪验证记录](docs/i4-verification.md)
- [I4 实测基线：AI 评测、JMeter、Allure/E2E](docs/metrics/baseline.md)
- [可视化前端说明](web-client/README.md)
- [GitHub Actions CI 运行记录](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/49506204843)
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

# 项目二单元测试
cd ai-assistant
.\.venv\Scripts\python -m pytest

# 项目二本地联调（另开终端启动 stub 与演示实例）
cd ..
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-ai-stub.ps1 -Mode normal
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment demo

# 项目三：先启动 MySQL/Redis、项目一 test 实例（8081）、
# 项目二 test 实例（8001）与 stub（9000），再执行：
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-tests.ps1 -Suite all

# 只跑框架单元测试（不需要外部服务）
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-tests.ps1 -Suite unit

# JMeter 本地冒烟
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-jmeter.ps1 -Plan all -Threads 1 -Rampup 1 -Duration 1

# 可视化前端（先启动项目一 8080 与项目二 8000 的 demo 实例）
cd web-client
npm install
npm run dev
# 浏览器打开 http://127.0.0.1:5173

# 前端测试与构建
npm run type-check
npm run test:unit
npm run build
npm run build:pages
```

## 约束

- 不提交 `.env`、本地环境文件、API Key、数据库密码、`target/`、`.venv/`、`.m2/`、`node_modules/`、`dist/`。
- 不依赖云服务器；后端和模型服务在本地运行，GitHub 负责源码、README、单测 CI 与静态前端 Pages，不提供 Spring Boot/FastAPI 在线运行环境。
- GitHub Pages 上的体验站是静态展示，只展示首页与项目总览；完整下单/订单会话/通知/发布/收藏/AI 对话需在本地启动 demo 后端与前端 dev server。
- 未实际执行的行为（如正式并发性能数据）不写成已完成；真实模型输出只验证协议与业务路径，不做内容硬断言。
