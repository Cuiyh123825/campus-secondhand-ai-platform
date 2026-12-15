# M2 项目二本机验证记录

日期：2026-12-15

环境：Windows、Python 3.13.1、MySQL 8.0.46、Redis 5.0.14.1；项目二演示实例使用端口 8000、演示库 `campus_market`、Redis DB0，测试实例使用端口 8001、测试库 `campus_market_it`、Redis DB1；模型调用使用本地 stub（端口 9000）。

## 单元测试

在 `ai-assistant` 目录执行：

```powershell
.\.venv\Scripts\python -m pytest -q tests
```

结果：`41 passed`。测试不连接 MySQL、Redis 或真实模型，覆盖配置加载、DFA 与流式过滤、敏感词刷新与上下文裁剪、模型流式协议解析、文案生成降级与重试、导购解析/检索/降级、接口与 stub 适配。测试过程存在 Starlette/Pydantic 依赖层 warning，未出现失败。

## 本地启动

先启动本地 MySQL/Redis，再分别启动 stub 和演示/测试实例：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-ai-stub.ps1 -Mode normal
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment demo
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment test
```

两个实例的 `GET /health` 均返回 `code=0`、`data.status=UP`。

## 接口冒烟

通过本地实例实际验证：

- **文案生成**：演示库 `POST /api/ai/copywriting` 返回规范 JSON，标题、描述、价格区间和 `degraded` 字段完整；使用 stub 模拟模型完成 `name`/`condition`/`purchasePrice`/`keywords` 的 Prompt 构造与结果解析。
- **非流式导购**：`{"question":"800以内九成新自行车","stream":false}` 返回数据库中的在售商品卡片（id=3、价格 350、成色 LIKE_NEW、分类运动户外）和模型摘要。
- **SSE 流式导购**：返回 `text/event-stream; charset=utf-8`，事件顺序为 `meta` → 多段 `delta` → `done`，`done` 中 `finishReason=stop`。
- **对话上下文**：Redis 中出现 `ai:guide:context:<uuid>`，TTL 约 1800 秒，内容包含最近一轮用户问题与完整回答。
- **无结果导购**：测试库商品为空时返回 `products=[]`、`degraded=true` 和中文无结果提示；单元测试确认该路径不调用模型。
- **输入安全**：含“代考”的文案/导购请求在建立 SSE 前被拒绝，返回 HTTP 400、`code=40001`；空 `name` 返回 HTTP 400、`code=40000` 参数校验错误。
- **模型失败处理**：单元测试覆盖首字前失败转 `fallback`、已输出后失败转 `error`、非流式失败返回降级结果，以及未预期的模型异常同样进入降级路径；真实模型超时未在本机验证。

验证结束后已删除本机 Redis 中生成的 AI 对话上下文，并停止 stub 与两个应用实例；MySQL/Redis 基础服务保留运行。

## 限制

- 本记录为 M2 阶段本机 stub 验证；M4 本地真实 DeepSeek 冒烟结果记录在 [M4 本地验证记录](m4-local-verification.md)。
- 本机验证使用 stub 与本地演示/测试数据；真实导购效果和价格样本充分性需要在本地演示库中复核。
- 项目三的接口自动化、JMeter 本地冒烟与 Allure 报告见 [M3 验证记录](m3-verification.md)；正式性能数据不在当前验收范围。
