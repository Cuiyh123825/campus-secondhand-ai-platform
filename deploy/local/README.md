# 本地 Windows 基础环境

按里程碑 M0 的约定，本地工具统一安装在 `D:\python\Project`，数据库与缓存只监听 `127.0.0.1`，不注册 Windows 服务；启停由本目录脚本管理。

## 已安装版本

| 工具 | 版本 | 目录 |
| --- | --- | --- |
| MySQL | 8.0.46 | `D:\python\Project\mysql-8.0.46-winx64` |
| Redis | 5.0.14.1 | `D:\python\Project\Redis-x64-5.0.14.1` |
| Apache JMeter | 5.6.3 | `D:\python\Project\apache-jmeter-5.6.3` |
| Allure CLI | 2.32.0 | `D:\python\Project\allure-2.32.0` |

JDK 17 与 Maven 保持原位置：`D:\Java\JDK17`、`D:\python\Project\Maven\apache-maven-3.9.11`。Python 3.13 为 `D:\python\Python 3.13.1`。

MySQL、Redis、JMeter、Allure 的入口目录已加入用户 PATH（修改前备份为 `D:\python\Project\env-backup\user-path-*.txt`）。新开终端后可直接使用 `mysql`、`mysqld`、`redis-cli`、`jmeter`、`allure` 命令。

## 启停命令

在仓库根目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-local.ps1
powershell -ExecutionPolicy Bypass -File .\deploy\local\status-local.ps1
powershell -ExecutionPolicy Bypass -File .\deploy\local\stop-local.ps1
```

- 启动脚本会创建两个进程：`mysqld`（3306）与 `redis-server`（6379），并在端口就绪后返回。
- MySQL 数据目录为 `D:\python\Project\data\mysql`，错误日志为 `D:\python\Project\logs\mysql\mysql-error.log`。
- Redis 配置为 `D:\python\Project\data\redis\redis.conf`，日志为 `D:\python\Project\logs\redis\redis.log`。
- 未注册系统服务，因此重启 Windows 后需要手动执行启动脚本。
- 不需要为了让 JMeter 或 Allure 常驻而启动任何进程；它们由测试命令调用。

## 数据库初始化

本地 MySQL 已按 `deploy\sql` 初始化。确需重新执行时使用：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\local\init-local-db.ps1
```

该脚本要求：

1. MySQL 正在运行；
2. 存在 `D:\python\Project\data\root.cnf`，内容为仅本机使用的 root 客户端配置（该文件不提交）。

脚本会幂等执行建库、建表、基础种子与演示种子，并按权限创建/刷新三个账号：

| 账号 | 权限 |
| --- | --- |
| `market_app` | 对 `campus_market` 与 `campus_market_it` 读写 |
| `ai_reader` | 仅对两库的 `product`、`category`、`sensitive_word` 只读 |
| `tester` | 仅对 `campus_market_it` 读写 |

账号密码只写在 `deploy\env\local\db-accounts.env`，该目录已被 `.gitignore` 忽略。

## 数据库备份与恢复

本机不采用容器化部署，备份直接使用 MySQL 客户端。备份文件写入 `deploy\local\backups\`（已忽略提交），文件名带数据库名、时间和可选标签，并包含 `DROP DATABASE`/`CREATE DATABASE`，用于完整恢复而不是增量恢复。

```powershell
# 备份演示库或测试库
powershell -ExecutionPolicy Bypass -File .\deploy\local\backup-db.ps1 -Database campus_market -Label before-change
powershell -ExecutionPolicy Bypass -File .\deploy\local\backup-db.ps1 -Database campus_market_it -Label before-i3

# 恢复（会删除并重建备份中的数据库，先停止连接该库的 market/AI 进程）
powershell -ExecutionPolicy Bypass -File .\deploy\local\restore-db.ps1 -BackupFile .\deploy\local\backups\campus_market-2026...sql -Force
```

- 两个脚本都读取未提交的 root 客户端配置 `D:\python\Project\data\root.cnf`，不把密码放进命令行或仓库。
- 备份不包含 MySQL 账号和授权，也不包含 Redis 数据；账号由 `init-local-db.ps1` 维护。
- 恢复会重建备份中的数据库，因此必须先停止项目一（以及读取同一库的项目二），并在恢复后重新启动和做健康检查。
- 当前只实现“手动备份 + 手动恢复”，没有自动调度、异地复制、保留策略或加密。

## 本地应用测试实例

| 项目 | 端口 | 数据库 | Redis DB | 环境文件 |
| --- | --- | --- | --- | --- |
| 项目一 demo | 8080 | `campus_market` | 0 | `deploy\env\local\market-server-demo.env` |
| 项目一 test | 8081 | `campus_market_it` | 1 | `deploy\env\local\market-server-test.env` |
| 项目二 demo | 8000 | `campus_market` | 0 | `deploy\env\local\ai-assistant-demo.env` |
| 项目二 test | 8001 | `campus_market_it` | 1 | `deploy\env\local\ai-assistant-test.env` |
| 项目三 | — | `campus_market_it` | — | `deploy\env\local\api-testing.env` |
| 可视化前端 | 5173 | 通过 Vite 代理访问 demo 8080/8000 | — | `web-client\.env.development` |

真实 DeepSeek Key 不写入仓库；本地演示冒烟时将 Key 填入未提交的 `ai-assistant-demo.env`，本地测试固定使用 stub（`ai-assistant-test.env` 指向 `127.0.0.1:9000`）。项目二与项目一必须使用同一个 `JWT_SECRET`（至少 32 字节，不能保留 `change-me`）；项目二只为已登录用户提供文案、导购和价格建议。

## 启动项目一

先在 `market-server` 目录执行 `mvn package -DskipTests`，再在仓库根目录运行：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-market-server.ps1 -Environment test
```

脚本读取未提交的 `deploy\env\local\market-server-*.env`，以前台方式启动并加载对应环境变量；默认 `test`（8081 / `campus_market_it` / Redis DB1），传 `-Environment demo` 使用 8080 / `campus_market` / Redis DB0。按 `Ctrl+C` 停止。启动时 Flyway 自动应用 `market-server/src/main/resources/db/migration`；已有旧表且无版本历史的库以 V1 为基线后应用 V2、V3、V4，新空库从 V1 顺序建表。测试环境额外关闭限流并把订单过期检查设为 1 秒，演示环境默认 60 秒。

## 启动项目二

项目二依赖本地 MySQL/Redis，并需要一个 OpenAI 兼容的模型服务。本地未配置真实 Key 时使用 stub：

```powershell
# 终端 1：stub 模型，127.0.0.1:9000
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-ai-stub.ps1 -Mode normal

# 终端 2：演示实例（8000 / campus_market / Redis DB0）
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment demo

# 或测试实例（8001 / campus_market_it / Redis DB1）
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment test
```

- 两个应用脚本都读取未提交的 `deploy\env\local\ai-assistant-*.env`，以前台方式运行；按 `Ctrl+C` 停止。环境文件中的 `JWT_SECRET` 必须与所连接项目一实例一致，否则受保护 AI 接口统一返回 401。
- stub 支持 `normal`、`slow`、`error`、`bad_json`、`disconnect`；`slow` 可通过 `-Delay` 指定额外延迟（秒）。
- 本地模型 Key 仅用于本地冒烟；不提交仓库、不回显。
- 本地验证记录见 `docs\m2-verification.md`；真实模型与 GitHub 发布见 `docs\m4-local-verification.md`。

## 启动可视化前端

先按上面的说明启动项目一 demo（8080）和项目二 demo（8000），再在仓库根目录执行：

```powershell
cd web-client
npm install
npm run dev
```

- 浏览器打开 <http://127.0.0.1:5173>；AI 页面为 `/#/ai/guide` 和 `/#/ai/copywriting`。
- Vite 代理把 `/api` 转发到项目一 8080，把 `/ai-api` 和 `/ai-health` 转发到项目二 8000，不需要改后端 CORS。
- 前端页面覆盖市集、商品详情/发布/编辑/下架、收藏、留言、登录注册、订单、通知、AI 导购、AI 文案、商品定价和项目总览。
- 测试与构建：

```powershell
npm run type-check
npm run test:unit
npm run build
npm run build:pages
```

- 本地验证与历史截图见 `docs\m5-visualization.md`；当前首页截图见 `docs\ui-screenshots.md`。GitHub Pages 已启用（Source=GitHub Actions），推送 `main` 后自动部署。

## 运行项目三

项目三的集成测试需要同时启动本地 MySQL/Redis、项目一 test 实例（8081）、项目二 test 实例（8001）和 stub（9000），并通过未提交的 `deploy\env\local\api-testing.env` 注入测试库账号、管理员凭据与测试地址。项目一 test 环境关闭限流、订单过期检查 1 秒；项目二 test 环境的 `JWT_SECRET` 必须与项目一一致，限流配额调高以避免测试间相互消耗。仓库根目录执行：

```powershell
# 启动/检查基础服务
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-local.ps1

# 三个应用/模型终端
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-ai-stub.ps1 -Mode normal
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-market-server.ps1 -Environment test
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment test

# 全部用例（Runner 会清理并重写 .tmp\allure-results）
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-tests.ps1 -Suite all

# JMeter 本地冒烟
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-jmeter.ps1 -Plan all -Threads 1 -Rampup 1 -Duration 1
```

- 项目三只操作 `campus_market_it`；DBClient 在连接前拒绝演示库名称。
- 集成测试的 fixture 会清理自己创建的商品、留言、收藏、测试用户和敏感词；Redis 测试库中的临时上下文/缓存可在验证后按本地需要清理。
- 本地验证记录见 `docs\m3-verification.md`。
