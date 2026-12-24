# 本地运行与 GitHub 发布

项目当前不部署到云服务器。三个项目在本地 Windows 上运行和验收，GitHub 托管一个公开 monorepo 的源码、README、确定性单元测试 CI 与 `web-client` 静态 GitHub Pages。GitHub 不提供 Spring Boot/FastAPI 的在线运行环境；项目三没有常驻服务，“运行”指 Pytest/Allure/JMeter 执行。

## 本机环境

- 已有 JDK 17：`D:\Java\JDK17`；Maven 3.9.11：`D:\python\Project\Maven\apache-maven-3.9.11`；Python 3.13.1：`D:\python\Python 3.13.1`。
- 已安装 MySQL 8.0.46、Redis 5.0.14.1、Apache JMeter 5.6.3、Allure CLI 2.32.0，位于 `D:\python\Project`。
- MySQL 和 Redis 只监听 `127.0.0.1`，不注册 Windows 服务；使用 `deploy/local/start-local.ps1`、`status-local.ps1`、`stop-local.ps1` 启停，`init-local-db.ps1` 幂等初始化库、种子与最小权限账号。
- 本地环境文件在 `deploy/env/local/`，已被 `.gitignore` 忽略。演示/测试端口、数据库和 Redis DB 的映射见 [本地环境说明](../deploy/local/README.md)。
- 项目不采用容器化部署；JMeter 与 Allure 由测试命令调用，不常驻。

## 本地演示启动

以下命令都在仓库根目录执行：

```powershell
# 基础服务
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-local.ps1
powershell -ExecutionPolicy Bypass -File .\deploy\local\status-local.ps1

# 项目一（演示：8080 / campus_market / Redis DB0）
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-market-server.ps1 -Environment demo

# 项目二（演示：8000 / campus_market / Redis DB0）
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment demo

# 可视化前端（5173，代理到上面的 8080 和 8000）
cd web-client
npm install
npm run dev
```

首次或重新初始化数据库时执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\local\init-local-db.ps1
```

项目二演示实例默认读取 `deploy/env/local/ai-assistant-demo.env`。真实 DeepSeek 冒烟需要在该未提交文件中设置：

```text
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=
LLM_MODEL=deepseek-chat
```

在本地未提交的 `ai-assistant-demo.env` 中，把真实 Key 填到 `LLM_API_KEY` 这一项的等号后面。测试和自动化验证默认使用本地 stub（`127.0.0.1:9000`）。Key 只放在未提交的本地环境文件中，不提交仓库、不写入日志或测试报告。

演示启动后可访问：

- 项目一：`http://127.0.0.1:8080/api/health`、Knife4j `http://127.0.0.1:8080/doc.html`
- 项目二：`http://127.0.0.1:8000/health`、`POST /api/ai/copywriting`、`POST /api/ai/price-advice`、`POST /api/ai/guide`（后三者需要与市场端一致的 JWT）
- 可视化体验站：`http://127.0.0.1:5173`，AI 页面为 `/#/ai/guide` 和 `/#/ai/copywriting`，另有订单、通知和订单会话页面

前端测试和构建在 `web-client` 目录执行：

```powershell
npm run type-check
npm run test:unit
npm run build
npm run build:pages
```

`build:pages` 使用 `VITE_SHOWCASE=1`、基础路径 `/campus-secondhand-ai-platform/` 和 hash 路由，只允许首页与项目总览，使用演示数据；不包含本地 Key 或环境文件。

## 本地测试与清理

项目三集成测试使用独立测试实例：项目一 `8081`、项目二 `8001`、stub `9000`、库 `campus_market_it`、Redis DB1。

```powershell
# 测试实例
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-ai-stub.ps1 -Mode normal
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-market-server.ps1 -Environment test
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment test

# 项目三全部用例（含 Allure）
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-tests.ps1 -Suite all

# JMeter 本地冒烟
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-jmeter.ps1 -Plan all -Threads 1 -Rampup 1 -Duration 3
```

停止应用与测试实例时按对应终端 `Ctrl+C`；基础服务用 `stop-local.ps1` 停止。I1 测试实例通过 `deploy/env/local/market-server-test.env` 关闭限流并把订单过期设为短时间，AI 测试配额也调高；这些参数只用于回归，生产默认值见各项目 README。图片上传使用本机 `MARKET_UPLOAD_DIR`（默认 `market-server/uploads`，已忽略），不写数据库。详细本地验证见 [本地环境说明](../deploy/local/README.md)、[M1 验证记录](m1-verification.md)、[M2 验证记录](m2-verification.md)、[M3 验证记录](m3-verification.md)、[M4 本地验证记录](m4-local-verification.md)、[I1 验证记录](i1-verification.md)、[I2 验证记录](i2-verification.md)、[I3 验证记录](i3-verification.md) 和 [I4 验证记录](i4-verification.md)。

## GitHub 发布

- 一个公开 monorepo 包含三个项目与 `web-client`；`main` 为默认分支，根 README 提供三个项目、前端源码与 GitHub Pages 的链接。
- `.github/workflows/ci.yml` 在 push/pull_request 时运行五个 job：项目一 `mvn -B test`（JDK 17）、项目二 `python -m pytest`（Python 3.13）、项目三 `python -m pytest tests/unit`（Python 3.13）、`web-client` 的 `npm run type-check && npm run test:unit && npm run build`（Node 22），以及 `integration`。前四个是不依赖外部服务的单测/构建 job；`integration` 使用 MySQL 8、Redis 7 服务容器，启动市场/AI/stub 测试实例并运行 `api-testing/tests/integration`（当前 61 个），I4 起还安装 Chromium、运行 Playwright E2E，并分别上传 API 与 E2E 的 Allure 原始结果；本地合并 HTML 报告由 `allure generate` 生成。该 job 的本地等效链路已验证，GitHub Actions [run 51507683967](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683967) 的 5 个 job 全部通过。
- `.github/workflows/pages.yml` 在 `main` 推送或手动触发时执行 `npm ci && npm run build:pages` 并部署静态站点到 GitHub Pages。
- Pages 已在仓库 `Settings → Pages` 启用（**Build and deployment / Source** = **GitHub Actions**）。`.github/workflows/pages.yml` 在推送 `main` 后自动部署；若修改了 Pages Source 或禁用了 Pages，需要重新启用后手动运行工作流。
- 推送前确认 `deploy/env/local/`、`.env`、`.tmp/`、`.m2/`、`node_modules/`、`dist/` 等被忽略；不要把真实 Key、数据库密码或本地环境文件提交到仓库。
- GitHub Pages 只托管静态前端（首页与项目总览），不代理项目一/项目二，也不托管后端在线服务；项目链接指向仓库内各项目 README。

## 历史/可选部署

`deploy/systemd/` 与旧的 Linux 服务器部署说明不再属于当前验收范围，仅作为后续自行部署时的参考。当前三项目验收以本机演示、本机自动化和 GitHub 单测 CI 为准。

## 当前状态

- M0：本地工具、数据库、Redis、启停脚本与本地环境模板就绪。
- M1：项目一后端完成，42 个单元测试通过，已做本地接口冒烟。
- M2：项目二完成，41 个单元测试通过，已用 stub 完成本地接口联调。
- M3：项目三完成，45 个自动化测试通过，Allure 结果已生成，JMeter 本地冒烟通过。
- M4：本地完整运行、真实 DeepSeek 冒烟和 GitHub 发布已完成；首次 CI [run 49506204843](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/49506204843) 三个 job 通过，执行结果记录在 [M4 本地验证记录](m4-local-verification.md)。
- M5：`web-client` 可视化体验站本地功能与验证完成（29 个 Vitest，type-check/build/build:pages 通过），GitHub Pages 已启用（Source=GitHub Actions），线上部署由 Pages 工作流自动执行；记录见 [M5 可视化验证记录](m5-visualization.md)。
- I1：交易闭环、订单会话、通知、管理员兜底、AI 鉴权与价格建议已完成后端和前端接入；本地验证为项目一 44、项目二 65、项目三集成 45 + 单测 9、前端 53，全新空库 Flyway V1+V2+V3 后 API 集成 45 通过，记录见 [I1 验证记录](i1-verification.md)。当前 CI 为五个 job（新增 `integration`），远端运行结果以 GitHub Actions 页面为准；交易不含在线支付。
- I2（本轮计划内完成）：AI 卖家议价助手、完成订单双端评价与信用摘要、AI 导购多轮结构化偏好合并、关键词放宽提示和候选商品事实校验场景已完成接入；当前本地验证为项目一 46、项目二 82、项目三集成 52 + 单测 9、前端 61，另有 Playwright E2E 1 passed（系统 Chrome，真实市场服务 + Vite 代理）。记录见 [I2 验证记录](i2-verification.md) 与 [I3 验证记录](i3-verification.md)。
- I3（本轮本机范围完成）：举报、管理员下架/禁用/恢复、用户禁用即时生效、审计日志、管理员前端和本机数据库手动备份/恢复已完成；API 集成 52 个、market 单测 46 个、前端 61 个通过。项目不采用容器化部署；自动备份调度、异地复制、加密、保留策略和真实云部署仍未开始。
- I4（功能与本地实测完成）：商品图片上传、AI 文案回填发布页和 `X-Request-Id` 贯穿已完成；本地验证为市场 46、AI 82、API 70（61 集成 + 9 框架）、前端 62、Playwright E2E 1、Allure 71。真实 DeepSeek 评测、24 轮默认配额 JMeter、6 轮缓存关闭对比、9 轮 AI 容量补充和 CI E2E 配置记录在 [I4 实测基线](metrics/baseline.md)；I4 提交已由 [CI run 51507683967](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683967) 全部 5 个 job 通过。
