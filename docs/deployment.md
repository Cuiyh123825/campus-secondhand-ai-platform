# 部署说明（本地环境已就绪，服务器待接入）

## 本机职责与环境

本机用于开发、编译、单元测试和本地联调，不作为最终性能证据环境。

- 已有 JDK 17：`D:\Java\JDK17`；Maven 3.9.11：`D:\python\Project\Maven\apache-maven-3.9.11`；Python 3.13.1：`D:\python\Python 3.13.1`。
- 已安装 MySQL 8.0.46、Redis 5.0.14.1、Apache JMeter 5.6.3、Allure CLI 2.32.0，统一位于 `D:\python\Project`。
- MySQL 和 Redis 仅监听 `127.0.0.1`，不注册 Windows 服务；使用 `deploy/local/start-local.ps1`、`status-local.ps1`、`stop-local.ps1` 启停，使用 `init-local-db.ps1` 幂等初始化库、种子和账号。
- 本地环境文件位于 `deploy/env/local/`，已被 `.gitignore` 忽略。本地演示实例与测试实例使用不同端口、数据库和 Redis DB，具体映射见 [本地环境说明](../deploy/local/README.md)。
- 不使用 Docker。JMeter 与 Allure 由测试命令调用，不常驻。

## 服务器要求

- Ubuntu 22.04 / 24.04（其他发行版亦可，脚本按实际系统调整），建议 2C4G 起；做压测建议 4C8G 或将压测机与应用机分开。
- 可 sudo 安装：OpenJDK 17、MySQL 8、Redis、Python 3.10+、JMeter 5.6.x、Allure CLI。
- 安全组/防火墙只开放必要的应用端口（默认 8080、8000），MySQL 3306 与 Redis 6379 仅本机/内网访问。
- 服务器可访问 Maven Central / PyPI / DeepSeek API（或提供代理）。
- 真实 `LLM_API_KEY` 只写入服务器环境文件（权限 600）或密钥管理器，不提交仓库、不写入日志和测试报告。

## 部署步骤（后续由 `deploy/server-setup.sh` 自动化）

1. 安装依赖服务并启动 MySQL、Redis。
2. 执行 `deploy/sql` 脚本初始化演示库与测试库，并创建最小权限账号。
3. 配置 `deploy/env` 模板为服务器实际 `.env`（权限 600，不提交仓库）。
4. 本机 `mvn package` 后将 jar 同步到服务器，启动 systemd 服务；项目二使用 venv/uvicorn 启动。
5. 服务器上执行项目三的 pytest、Allure、JMeter 与验收脚本并保存证据。

## 当前状态

- M0：本地工具、数据库、Redis、启停脚本与本地环境模板已就绪。
- M1：项目一（`market-server`）后端已完成；42 个单元测试通过；本地 8081 测试实例冒烟通过（认证、商品、收藏、留言树、管理员权限、DFA 热更新、Redis 缓存键），验证后已清理测试数据。本地启动入口为 `deploy/local/run-market-server.ps1 -Environment test`。
- M2：项目二（`ai-assistant`）已完成；41 个单元测试通过；本地 8000/8001 实例分别在演示库/测试库上完成文案、导购、SSE、上下文、敏感词和降级联调，验证后已清理 Redis 上下文并停止应用实例。本地模型使用 stub（`:9000`）；真实 DeepSeek、服务器部署、systemd 与正式验收待 M4。
- M3：项目三（`api-testing`）接口自动化与基础性能测试框架已在本地完成并验证；45 个测试通过（框架单测 9、P1/P2 集成 36），Allure 报告已生成，JMeter 3 个计划以 1 线程冒烟通过；本地验证记录见 `docs/m3-verification.md`。Gitee Actions 模板因无远端尚未执行，正式压测、真实 DeepSeek 联调与服务器验收待 M4。
- 服务器尚未接入；部署脚本、systemd 单元与正式验收记录在后续里程碑补齐，未实际执行前均标记为“待验证”。
