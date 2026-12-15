# 本地运行与 GitHub 发布

项目当前不部署到云服务器。三个项目在本地 Windows 上运行和验收，GitHub 托管一个公开 monorepo 的源码、README、确定性单元测试 CI 与 `web-client` 静态 GitHub Pages。GitHub 不提供 Spring Boot/FastAPI 的在线运行环境；项目三没有常驻服务，“运行”指 Pytest/Allure/JMeter 执行。

## 本机环境

- 已有 JDK 17：`D:\Java\JDK17`；Maven 3.9.11：`D:\python\Project\Maven\apache-maven-3.9.11`；Python 3.13.1：`D:\python\Python 3.13.1`。
- 已安装 MySQL 8.0.46、Redis 5.0.14.1、Apache JMeter 5.6.3、Allure CLI 2.32.0，位于 `D:\python\Project`。
- MySQL 和 Redis 只监听 `127.0.0.1`，不注册 Windows 服务；使用 `deploy/local/start-local.ps1`、`status-local.ps1`、`stop-local.ps1` 启停，`init-local-db.ps1` 幂等初始化库、种子与最小权限账号。
- 本地环境文件在 `deploy/env/local/`，已被 `.gitignore` 忽略。演示/测试端口、数据库和 Redis DB 的映射见 [本地环境说明](../deploy/local/README.md)。
- 不使用 Docker。JMeter 与 Allure 由测试命令调用，不常驻。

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
- 项目二：`http://127.0.0.1:8000/health`、`POST /api/ai/copywriting`、`POST /api/ai/guide`
- 可视化体验站：`http://127.0.0.1:5173`，AI 页面为 `/#/ai/guide` 和 `/#/ai/copywriting`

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

停止应用与测试实例时按对应终端 `Ctrl+C`；基础服务用 `stop-local.ps1` 停止。详细本地验证见 [本地环境说明](../deploy/local/README.md)、[M1 验证记录](m1-verification.md)、[M2 验证记录](m2-verification.md)、[M3 验证记录](m3-verification.md) 和 [M4 本地验证记录](m4-local-verification.md)。

## GitHub 发布

- 一个公开 monorepo 包含三个项目与 `web-client`；`main` 为默认分支，根 README 提供三个项目、前端源码与 GitHub Pages 的链接。
- `.github/workflows/ci.yml` 在 push/pull_request 时运行四个确定性单测 job：项目一 `mvn -B test`（JDK 17）、项目二 `python -m pytest`（Python 3.13）、项目三 `python -m pytest tests/unit`（Python 3.13）、`web-client` 的 `npm run type-check && npm run test:unit && npm run build`（Node 22）。CI 不启动 MySQL/Redis，不执行依赖本地服务的集成测试。
- `.github/workflows/pages.yml` 在 `main` 推送或手动触发时执行 `npm ci && npm run build:pages` 并部署静态站点到 GitHub Pages。
- Pages 工作流已通过 `actions/configure-pages` 的 `enablement: true` 在首次运行时尝试自动启用 Pages。若仓库策略要求手动操作，在仓库 `Settings → Pages` 把 **Build and deployment / Source** 设为 **GitHub Actions**，必要时重新运行 Pages 工作流。未启用时 Pages API 返回 404，工作流无法发布站点。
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
- M5：`web-client` 可视化体验站本地功能与验证完成（29 个 Vitest，type-check/build/build:pages 通过），GitHub Pages 工作流已就绪并配置自动启用尝试；推送后以 GitHub Actions 的 Pages 工作流结果为准，记录见 [M5 可视化验证记录](m5-visualization.md)。
- 当前 CI 已从首次的三个 job 扩展为四个 job（新增 `web-client`），后续运行结果以 GitHub Actions 页面为准。
