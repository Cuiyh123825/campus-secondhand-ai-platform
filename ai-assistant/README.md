# 项目二：二手交易 AI 智能导购与商品文案助手

FastAPI + DeepSeek（OpenAI 兼容接口）+ MySQL（只读）+ Redis + SSE。项目不引入向量数据库、Embedding 或本地大模型，采用“规则提取 + 数据库条件检索 + Prompt 拼接”的轻量方案。

## 当前状态：I1–I3 已完成，I4 增加请求追踪与实测评测

- **访问控制**：文案、导购和价格建议接口均要求 `Authorization: Bearer <market-server JWT>`。服务使用与市场后端一致的 `JWT_SECRET` 做 HS256 校验，只从签名中的 `userId` 取用户身份；`/health` 保持公开。未配置密钥时受保护接口统一返回 401，不退回匿名访问。
- **限流与配额**：按用户维度在 Redis 中做分钟级限流和每日请求配额；超限返回 HTTP 429、业务码 `42900` 和 `Retry-After`。Redis 不可用时记录告警并放行，不阻断主流程。模型请求统一带 `max_tokens` 上限。
- **AI 商品文案**：根据物品名称、成色、入手价、分类和卖家关键词，查询在售商品价格样本并构造 Prompt，生成标题、描述和价格区间；价格区间由服务端计算，模型只生成标题和描述。模型 JSON 解析失败时纠正重试一次，仍失败或输出未通过安全校验时返回模板文案并标记降级。
- **AI 价格建议**：`POST /api/ai/price-advice` 只依赖只读商品数据，按“同分类同成色 → 同分类任意成色 → 全站在售”选择样本；至少 3 个样本时用 Decimal 计算 P25/P50/P75，样本不足时按 `purchasePrice` 与成色系数回退；样本不足且未提供入手价时返回空区间并说明原因。模型只解释服务端价格，不拥有价格计算权。
- **AI 卖家议价助手（I2）**：`POST /api/ai/negotiate` 只允许商品发布者对在售商品使用。服务端根据参考价计算保底价、目标价，并决定 `ACCEPT` / `COUNTER` / `WALK_AWAY`；模型只生成可复制话术，不能改价格或决策，议价不落库、不自动发送、不修改订单。
- **智能导购**：从自然语言中提取预算、成色、分类别名和关键词，只查询 `ON_SALE` 且未删除的在售商品；无商品时不调用模型，直接返回提示。多轮对话会合并上一轮的预算/成色/分类/关键词，用户显式给出的新值优先；切换分类时丢弃旧分类关键词。关键词未命中但放宽后找到商品时，回答会明确提示“已放宽关键词”；放宽只移除关键词，预算/成色/分类边界不变。Redis 对话上下文以认证用户为作用域，使用 WATCH/MULTI 原子写入，最多 3 轮/6 条、总字符数受控，TTL 30 分钟。
- **SSE 流式输出**：`/api/ai/guide` 默认流式返回，事件为 `meta` → 心跳注释 → `delta`（多段）→ `done`；首字前失败发送 `fallback`，中途失败发送 `error`。`done` 携带 `finishReason` 与 `degraded`；模型输出按句缓冲后先做安全校验再输出，避免把 URL、联系方式或编造价格流给客户端。
- **敏感词与输出安全**：输入直接拒绝；流式输出保留跨 chunk 滑动缓冲过滤。模型输出统一拦截网址、邮箱、手机号/微信/QQ、二维码和站外支付引导；价格建议与导购还校验模型提到的金额只能来自服务端允许的价格集合，文案模型不得写任何新的价格数字。
- **降级**：MySQL 是必需依赖；模型超时、HTTP 错误、非法 JSON、空回答、未通过安全校验等情况由服务端兜底；Redis 是可选增强。
- **请求追踪（I4）**：FastAPI 中间件接受合法的 `X-Request-Id`（8–64 位，字母、数字、`.`、`_`、`-`），否则生成 32 位十六进制 ID；同一值写入响应头和日志上下文。前端所有 API/SSE 请求都携带该请求号，失败时在错误提示中展示。
- **真实评测（I4）**：使用真实 DeepSeek（`deepseek-chat`）在 30 条导购 + 10 条复跑 + 20 条文案的固定评测集上测量；结果和边界见 [I4 实测基线](../docs/metrics/baseline.md)，完整验证见 [I4 验证记录](../docs/i4-verification.md)。
- **测试**：`82 passed`，覆盖 DFA、流式过滤、敏感词刷新、上下文裁剪、JWT 鉴权、跨用户上下文隔离、限流/配额、价格区间与回退、议价边界与降级、多轮导购偏好合并与关键词放宽提示、候选商品事实上下文与允许价格白名单、提示词注入/恶意模型输出、SSE 心跳与降级、FastAPI 接口。测试不连接 MySQL、Redis 或真实模型。

## 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/health` | 健康检查（公开） |
| POST | `/api/ai/copywriting` | 商品文案生成（JSON，需 Bearer token） |
| POST | `/api/ai/price-advice` | 买家价格建议（JSON，需 Bearer token） |
| POST | `/api/ai/negotiate` | 卖家议价助手（JSON，需 Bearer token；仅商品发布者） |
| POST | `/api/ai/guide` | 智能导购；`stream` 默认 `true`，需 Bearer token |

普通接口返回 `{code, message, data}`；流式接口使用 `text/event-stream`。`copywriting` 的 `degraded=true` 表示价格样本不足或模型/解析/安全校验失败；`price-advice` 的 `degraded=true` 表示样本回退、无可用价格或模型解释降级；`negotiate` 的 `degraded=true` 表示话术走模板降级，决策与价格仍由服务端计算；`guide` 的 `degraded=true` 表示无匹配商品或模型降级。

调用 AI 接口的请求头示例：

```http
Authorization: Bearer <market-server 登录后获得的 JWT>
X-Request-Id: web-<uuid>
```

`web-client` 的 I1 改动已为文案、价格建议和导购请求补充 Bearer token，并接入订单与通知页面；I2 议价面板同样使用 Bearer token。M2 历史接口契约见 [接口契约](../docs/api-contract.md)；I1/I2 新增的鉴权、限流、价格建议和议价字段以本 README 为准，验证记录见 [I1 验证记录](../docs/i1-verification.md) 与 [I2 验证记录](../docs/i2-verification.md)。

## 鉴权、限流与价格规则

- **JWT**：`JWT_SECRET` 必须与市场后端一致且至少 32 字节；默认空值、`change-me` 类占位值都会被拒绝。`JWT_ISSUER` 可选：市场后端当前不签发 `iss`，保持为空即可；若配置，则 token 的 `iss` 必须一致。
- **身份来源**：只读取签名校验后的 `userId`；请求 body 不接收 `userId`、`buyerId` 等身份字段，不写订单、不修改商品。
- **限流配置**：`RATE_LIMIT_PER_MINUTE`（默认 30）、`DAILY_REQUEST_QUOTA`（默认 300）、`GLOBAL_DAILY_REQUEST_QUOTA`（默认 2000，全站所有用户共享的每日上限）、`LLM_MAX_TOKENS`（默认 512）。空值或 `<=0` 表示关闭对应限制。全局配额与单请求 token 上限共同约束最坏情况下的模型调用量。
- **价格范围**：`SAME_CONDITION`（同分类同成色）、`CATEGORY`（同分类任意成色）、`ALL`（全站在售）；均不足 3 个样本时使用 `FALLBACK`（入手价 × 成色系数），无入手价则返回 `low/mid/high = null`、`degraded=true` 和 `fallbackReason`。`confidence`、`basis`、`sampleCount`、`scope` 只在响应中返回给调用方。
- **成色口径**：统一使用数据库口径 `NEW=全新`、`LIKE_NEW=九成新`、`GOOD=七成新`、`FAIR=五成新及以下`；文案、价格建议和导购共用同一份映射。

## 单元测试

```powershell
cd ai-assistant
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pytest -q tests -p no:cacheprovider
```

单元测试不连接 MySQL、Redis 或真实模型。当前结果：`82 passed`（仅有第三方库 DeprecationWarning）。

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

本地环境文件位于 `deploy/env/local/ai-assistant-*.env`，已被 `.gitignore` 忽略；本地账号只读数据库，不提交密码或 Key。启动前为 AI 实例配置与市场后端相同的 `JWT_SECRET`；`GET /health` 不需要 token。演示/测试实例启动后，`GET /health` 返回 `code=0`。

stub 支持 `normal`、`slow`、`error`、`bad_json`、`disconnect` 模式；`slow` 可配合 `-Delay` 调整延迟，用于联调超时和降级路径。

## 目录

```text
app/
  main.py           FastAPI 入口、统一异常处理、JWT/限流依赖与五个接口
  config.py         环境变量配置
  schemas.py        请求/响应模型（camelCase JSON）
  auth.py           JWT 校验与 AuthenticatedUser
  rate_limit.py     Redis 用户限流与每日配额
  conditions.py     成色标签/系数与问题成色解析的唯一来源
  pricing.py        只读样本驱动的确定性价格计算
  price_advice.py   买家价格建议与解释
  negotiation.py    卖家议价决策边界与话术生成
  output_safety.py  模型输出的联系方式/价格/支付安全校验
  dfa.py            普通 DFA 与流式输出过滤器
  sensitive.py      敏感词加载、周期刷新与热替换
  db.py             只读 MySQL 查询
  llm.py            OpenAI 兼容模型客户端
  copywriting.py    文案生成与价格参考
  guide.py          查询解析、导购检索、SSE 与非流式输出
  context.py        按用户隔离的 Redis 对话上下文
tools/stub_llm.py   本地/测试用 stub 模型服务
tests/              单元测试
```

## 模型配置

环境变量见 [环境配置模板](../deploy/env/ai-assistant.env.example)（模板若尚未同步新增项，请按上文的 `JWT_SECRET`、`JWT_ISSUER`、`RATE_LIMIT_PER_MINUTE`、`DAILY_REQUEST_QUOTA`、`LLM_MAX_TOKENS`、`SSE_HEARTBEAT_SECONDS` 补齐）。真实 DeepSeek 冒烟时，将 `LLM_BASE_URL` 指向 `https://api.deepseek.com`，并把 `LLM_API_KEY` 写入未提交的 `deploy/env/local/ai-assistant-demo.env`；Key 不提交仓库、不写入日志或测试报告。测试实例固定使用本地 stub，不依赖真实 Key。项目在本地运行，不依赖服务器部署。
