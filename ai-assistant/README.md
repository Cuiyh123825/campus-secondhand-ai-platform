# 项目二：二手交易 AI 智能导购与商品文案助手

FastAPI + DeepSeek（OpenAI 兼容接口）+ MySQL（只读）+ Redis + SSE。项目不引入向量数据库、Embedding 或本地大模型，采用“规则提取 + 数据库条件检索 + Prompt 拼接”的轻量方案。

## 当前状态：M2 已完成

- **AI 商品文案**：根据物品名称、成色、入手价、分类和卖家关键词，查询在售商品价格样本并构造 Prompt，生成标题、描述和价格区间；模型输出为 JSON，解析失败时纠正重试一次，仍失败则返回模板文案并标记降级。
- **智能导购**：从自然语言中提取预算、成色、分类别名和关键词，只查询 `ON_SALE` 且未删除的在售商品；无商品时不调用模型，直接返回提示。
- **SSE 流式输出**：`/api/ai/guide` 默认流式返回，事件为 `meta` → `delta`（多段）→ `done`；首字前失败发送 `fallback`，中途失败发送 `error`。
- **对话上下文**：Redis 缓存最近对话，最多 3 轮/6 条、总字符数受控，TTL 30 分钟；上下文只使用完整回答，Redis 故障时关闭上下文增强但不阻断请求。
- **敏感词**：输入直接拒绝；流式输出使用跨 chunk 滑动缓冲过滤，避免敏感词被拆到两个 chunk 后漏检；词库从 `sensitive_word` 加载并周期性刷新。
- **降级**：MySQL 是必需依赖；模型超时、HTTP 错误、非法 JSON、空回答等情况由服务端兜底；Redis 是可选增强。
- **测试**：`41 passed`，覆盖 DFA、流式过滤、敏感词刷新、上下文裁剪、模型协议解析、文案生成、导购检索/降级和 FastAPI 接口。本地验证记录见 [M2 验证记录](../docs/m2-verification.md)。

## 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 健康检查 |
| POST | `/api/ai/copywriting` | 商品文案生成（JSON） |
| POST | `/api/ai/guide` | 智能导购；`stream` 默认 `true` |

完整请求/响应结构与错误码见 [接口契约](../docs/api-contract.md)。普通接口返回 `{code, message, data}`；流式接口使用 `text/event-stream`。`copywriting` 的 `degraded=true` 表示价格样本不足或模型/解析失败；`guide` 的 `degraded=true` 表示无匹配商品或模型降级。

## 单元测试

```powershell
cd ai-assistant
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pytest -q tests
```

单元测试不连接 MySQL、Redis 或真实模型。

## 本地运行

本地 MySQL/Redis 已安装在 `D:\python\Project`，先启动基础服务：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-local.ps1
```

无 Key 的本地联调使用 stub 模型：

```powershell
# 终端 1：stub LLM，监听 127.0.0.1:9000
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-ai-stub.ps1 -Mode normal

# 终端 2：演示实例（8000 / campus_market / Redis DB0）
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment demo

# 或用测试实例（8001 / campus_market_it / Redis DB1）
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment test
```

本地环境文件位于 `deploy/env/local/ai-assistant-*.env`，已被 `.gitignore` 忽略；本地账号只读数据库，不提交密码或 Key。演示/测试实例启动后，`GET /health` 返回 `code=0`。

stub 支持 `normal`、`slow`、`error`、`bad_json`、`disconnect` 模式；`slow` 可配合 `-Delay` 调整延迟，用于联调超时和降级路径。

## 目录

```text
app/
  main.py           FastAPI 入口、统一异常处理与三个接口
  config.py         环境变量配置
  schemas.py        请求/响应模型（camelCase JSON）
  dfa.py            普通 DFA 与流式输出过滤器
  sensitive.py      敏感词加载、周期刷新与热替换
  db.py             只读 MySQL 查询
  llm.py            OpenAI 兼容模型客户端
  copywriting.py    文案生成与价格参考
  guide.py          查询解析、导购检索、SSE 与非流式输出
  context.py        Redis 对话上下文
tools/stub_llm.py   本地/测试用 stub 模型服务
tests/              单元测试
```

## 模型配置

环境变量见 [环境配置模板](../deploy/env/ai-assistant.env.example)。真实 DeepSeek 冒烟时，将 `LLM_BASE_URL` 指向 `https://api.deepseek.com`，并把 `LLM_API_KEY` 写入未提交的 `deploy/env/local/ai-assistant-demo.env`；Key 不提交仓库、不写入日志或测试报告。测试实例固定使用本地 stub，不依赖真实 Key。项目在本地运行，不依赖服务器部署。
