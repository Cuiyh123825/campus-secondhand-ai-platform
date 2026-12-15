# M4 本地验证与 GitHub 发布记录

日期：2026-12-15

仓库：<https://github.com/Cuiyh123825/campus-secondhand-ai-platform>

## 本地自动化测试

- 项目一（`market-server`）：`mvn test`，`Tests run: 42, Failures: 0, Errors: 0, Skipped: 0`，`BUILD SUCCESS`。
- 项目二（`ai-assistant`）：`.venv\Scripts\python -m pytest -q tests`，`41 passed`；依赖层存在 25 条 warning，无失败。
- 项目三（`api-testing`）：`run-tests.ps1 -Suite all`，`45 passed in 14.42s`（框架单测 9、P1/P2 集成 36）；Allure 报告生成于 `.tmp/allure-report/index.html`。

## 本地演示与真实模型

- 项目一 demo（`8080`）：`GET /api/health` 返回 `code=0`；`GET /api/products?page=1&size=2` 返回 `code=0`、`total=3`；Knife4j `GET /doc.html` 返回 HTTP 200。
- 项目二 demo（`8000`）：`GET /health` 返回 `code=0`；使用本地未提交的真实 `LLM_API_KEY`、模型 `deepseek-chat` 验证通过。
  - `POST /api/ai/copywriting`：`code=0`、`degraded=false`，返回非空标题和描述，建议价格区间 `69-235`。
  - `POST /api/ai/guide`（`stream=false`）：`code=0`、`degraded=false`，返回 1 个匹配商品，模型回答长度 112 字符。
  - `POST /api/ai/guide`（`stream=true`）：HTTP 200、`text/event-stream; charset=utf-8`；事件序列包含 1 次 `meta`、55 次 `delta`、1 次 `done`，`finishReason=stop`，`meta` 含 1 个商品。
- 真实 Key 只存放在未提交的 `deploy/env/local/ai-assistant-demo.env`；本地演示进程仍可运行，MySQL/Redis 保持启动。

## GitHub 发布

- 发布仓库为 <https://github.com/Cuiyh123825/campus-secondhand-ai-platform>，默认分支 `main`；首次发布提交 `cdc7e46`。
- `.github/workflows/ci.yml` 在 push/pull_request 时运行三个确定性单测 job；不启动 MySQL/Redis，不执行集成测试。
- CI 实际结果：[run 49506204843](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/49506204843) 状态 `success`，三个 job 全部 `success`（market-server unit tests、ai-assistant unit tests、api-testing unit tests）。

## 限制

- 本地 JMeter 仅做单线程冒烟，不提供正式并发或性能提升数据。
- 真实模型回答只验证 HTTP、JSON/SSE 协议、商品检索与降级路径，不对生成内容做硬断言；重复调用结果可能变化。
- 项目三集成测试依赖本地 test 实例与 stub，GitHub CI 只运行框架单测。
