# I4 实测基线：AI 评测、JMeter 压测与 Allure/E2E

测量日期：2026-12-24（Asia/Shanghai）。本文件记录改代码后的本地可复现基线；原始数据和 HTML 报告位于 `docs/metrics/artifacts/`。它服务于“项目二/项目三/前端”的工程证据，不代表线上流量、用户增长或生产 SLA。

## 1. 环境与边界

- 主机：Windows 11，AMD Ryzen 7 5800U（8 核 16 线程），内存 15.4 GB；测试服务、JMeter、MySQL、Redis 与浏览器在同一台机器上，结果是**本机联合测量**，不是独立压测机 → 被测机的网络模型。
- 软件：JDK 17、Node 22.22.2、Python 3.13.1、MySQL 8.0.46、Redis 5.0.14.1、JMeter 5.6.3、Allure 2.32.0、Playwright 1.66.1。
- 真实模型：`deepseek-chat`，`https://api.deepseek.com`；Key 仅在本机未提交的 `deploy/env/local/ai-assistant-demo.env`。JMeter 的 AI 接口使用本地 stub，不能把其 RPS 当作 DeepSeek 模型容量。
- 数据：压测使用测试库 `campus_market_it` 的现有商品数据，商品缓存为 Redis test DB1；AI 评测使用独立固定商品目录（18 条商品）和 30/20 条评测集。
- 不代表：真实用户、真实线上流量、生产 QPS/SLA、付费转化、用户留存、线上文案采纳率。

## 2. 测试与构建基线

| 检查 | 结果 |
|---|---|
| market-server 单元测试 `mvn test` | 46 passed，7.93 s |
| ai-assistant 单元测试 `pytest tests -q -p no:cacheprovider` | 82 passed，1.28 s（49 个第三方 DeprecationWarning） |
| api-testing 全量 `run-tests.ps1 -Suite all` | 70 passed（61 集成 + 9 框架），16.08 s |
| web-client `npm run test:unit -- --run` | 62 passed（12 个文件），4.05 s |
| web-client `npm run type-check` / `npm run build` | passed；build 3.68 s |
| Playwright E2E `npm run test:e2e` | 1 passed，9.8 s（系统 Chrome + Vite 代理） |
| Allure 合并报告 | 71 条（70 API + 1 E2E）；本地生成于 `artifacts/allure-html/index.html`（生成物不入库，CI 上传原始结果 artifact） |
| 前端生产产物 | 71 个文件，1,173.23 KB；主 JS `index-BEeykbqV.js` 142.16 KB（gzip 53.64 KB），主 CSS `index-CXEO1UEt.css` 15.79 KB（gzip 3.77 KB） |
| CI 拓扑 | 5 个 job；I4 的 E2E/CI 改动由 [run 51507683967](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683967) 全部 5 个 job 通过验证；上一次 I1–I3 基线 run `50960024959` 也通过 |

基线之前的历史数字（I2/I3 文档中的 46/82/52/61）不覆盖 I4 的 `61 集成 + 9 框架`、`62 前端` 与 `71 Allure`。

## 3. 真实 DeepSeek AI 评测

### 3.1 方法

- 导购 30 条（其中 10 条走流式 SSE），10 条第二次复跑；文案 20 条；共 60 次生成与 60 次固定 rubric judge（judge 也用 DeepSeek），总 120 次模型调用。
- 每次 judge 记录相关/事实/可操作或标题/描述/价格分数；导购通过模型读取服务端返回的候选商品和允许价格集合，检测商品名/价格虚构。
- 原始结果：`artifacts/ai-eval-baseline.json`（含每条答案、检索命中、降级标记、延迟和 judge 理由）；汇总为 `summary`。

### 3.2 结果

| 指标 | 导购（30 条） | 导购复跑（10 条） | 文案（20 条） |
|---|---:|---:|---:|
| R@1 / R@3 / R@5 | 1.00 / 1.00 / 1.00 | — | — |
| same top-1 / Jaccard | — | 1.00 / 1.00 | — |
| fallback 降级 | 3 / 30（10.0%） | 0 / 10 | 4 / 20（20.0%） |
| 语义均分（5 分制） | 相关 4.533 / 事实 4.300 / 可用 3.433 | — | 标题 4.8 / 描述 4.4 / 价格 3.05 |
| judge ≥4 的样本 | 相关 27/30、事实 26/30、可用 18/30 | — | 标题 18/20、描述 19/20、价格 10/20 |
| 端到端延迟 | 均值 1063.3 ms / P95 1506.4 ms | — | 均值 1213.3 ms |
| 流式 TTFT（10 条） | 均值 884.7 ms / P95 1536.8 ms | — | — |

- 文案文本（标题 + 描述均 ≥4）通过 19/20（95%）；把价格建议也纳入综合判定时通过 10/20（50%）。
- Judge 用量：60 calls，20,438 prompt tokens + 4,440 completion tokens；整轮耗时 121.0 s。
- 检索命中不是 LLM 生成能力的单独证明：导购检索由规则 + MySQL 完成，R@1/3/5 反映候选检索；答案质量必须结合语义、事实性与降级率看。

### 3.3 诚实结论

- 固定评测集上的商品检索命中为 100%，复跑 top-1/Jaccard 为 1.0；这是“可复现的基线”，不是线上召回率。
- 事实一致性均分 4.3/5，但只有 26/30 条达到 ≥4；3/30 次导购发生模型降级，不能写成“100% 准确”。
- 可用性均分 3.43/5、仅 18/30 条 ≥4，是主要弱项；下一步优先让回答给出更明确的选择依据和预算解释。
- 价格建议 3.05/5、综合通过率 50%，价格区间受样本规模影响明显；不把价格质量包装成已解决。
- Judge 与生成使用同一模型，存在同源偏好偏差；评测集和商品目录固定，未做线上 A/B 或真实用户采纳率。

## 4. JMeter 本地压测

统一参数：30 s、ramp-up 5 s、5/10/20 线程；测试 AI 实例（8001）、stub 模型（9000）、市场 test 实例（8081）。默认测试配额为每分钟 1000、每日 300、全局每日 100000；触发的 429 被保留为错误，不用成功样本数掩盖。

### 4.1 8 接口 × 3 线程档（24 轮）

原始表：`artifacts/jmeter/jmeter-baseline.csv`（JSON 同上）。RPS 为 JMeter 日志计算的样本吞吐；AI 的 RPS 包含 429 响应。

| 计划 | 线程 | 样本 | 错误 | 错误率 | RPS | 平均 ms | P95 ms | P99 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| product-list | 5 | 199880 | 0 | 0.00% | 6685.173 | 0.63 | 1 | 3 |
| product-list | 10 | 360144 | 0 | 0.00% | 12042.936 | 0.69 | 1 | 2 |
| product-list | 20 | 474839 | 0 | 0.00% | 15870.287 | 1.08 | 2 | 3 |
| product-search | 5 | 239811 | 0 | 0.00% | 8015.074 | 0.52 | 1 | 1 |
| product-search | 10 | 337034 | 0 | 0.00% | 11267.141 | 0.74 | 1 | 2 |
| product-search | 20 | 494322 | 0 | 0.00% | 16525.323 | 1.02 | 2 | 2 |
| product-detail | 5 | 282514 | 0 | 0.00% | 9442.313 | 0.44 | 1 | 1 |
| product-detail | 10 | 366096 | 0 | 0.00% | 12240.738 | 0.68 | 1 | 2 |
| product-detail | 20 | 492230 | 0 | 0.00% | 16450.438 | 1.04 | 2 | 3 |
| product-categories | 5 | 203623 | 0 | 0.00% | 6807.629 | 0.62 | 1 | 2 |
| product-categories | 10 | 353802 | 0 | 0.00% | 11826.514 | 0.71 | 1 | 2 |
| product-categories | 20 | 439206 | 0 | 0.00% | 14689.655 | 1.16 | 2 | 8 |
| notifications | 5 | 116316 | 0 | 0.00% | 3887.437 | 1.12 | 2 | 2 |
| notifications | 10 | 192267 | 0 | 0.00% | 6426.680 | 1.33 | 2 | 3 |
| notifications | 20 | 238867 | 0 | 0.00% | 7981.122 | 2.23 | 5 | 16 |
| ai-guide | 5 | 23338 | 22338 | 95.72% | 779.805 | 5.93 | 8 | 24 |
| ai-guide | 10 | 26523 | 25523 | 96.23% | 886.197 | 10.39 | 13 | 45 |
| ai-guide | 20 | 29251 | 29251 | 100.00% | 977.183 | 18.83 | 23 | 28 |
| ai-copywriting | 5 | 12386 | 12318 | 99.45% | 404.586 | 11.49 | 6 | 8 |
| ai-copywriting | 10 | 126 | 0 | 0.00% | 4.048 | 2296.29 | 2517 | 3693 |
| ai-copywriting | 20 | 133 | 0 | 0.00% | 4.050 | 4447.15 | 5610 | 6137 |
| ai-price-advice | 5 | 126 | 0 | 0.00% | 4.050 | 1157.03 | 1302 | 1323 |
| ai-price-advice | 10 | 125 | 0 | 0.00% | 4.030 | 2306.75 | 2681 | 3731 |
| ai-price-advice | 20 | 131 | 0 | 0.00% | 4.106 | 4516.56 | 5655 | 7595 |

观察：

- 商品列表/搜索/详情在 20 线程下达到 14–16.6k RPS，0 错误；这是 18–39 条测试数据、本机 MySQL/Redis 与热缓存下的结果，不等同生产量级。
- 默认限流下，`ai-guide` 在 5/10/20 线程分别有 95.72%/96.23%/100% 的 429；其“RPS”包含被拒请求，不能当作模型容量。
- `ai-copywriting` 在 5 线程也在 400 RPS 附近触发 429；10/20 线程没有 429 但只有约 4 RPS，是 stub 的模拟延迟在起作用，不是 DeepSeek 模型延迟。
- `notifications` 是认证列表接口，20 线程 P99 16 ms、0 错误；它没有商品缓存，仍有本机 MySQL/Redis 的收益。

### 4.2 AI 容量补充（非默认配额）

为了区分“代码容量”和“默认 429 保护”，另起 8003 测试 AI 实例（独立数据库/Redis 命名空间、关闭分钟/用户/全局配额），只跑 AI 三接口 × 5/10/20。该组不能与默认配额组混用。

| 计划 | 线程 | 样本 | 错误 | RPS | 平均 ms | P95 ms | P99 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| ai-guide | 5 | 5714 | 0 | 190.893 | 24.32 | 35 | 47 |
| ai-guide | 10 | 5962 | 0 | 199.138 | 46.39 | 57 | 71 |
| ai-guide | 20 | 5886 | 0 | 196.226 | 93.96 | 116 | 139 |
| ai-copywriting | 5 | 111 | 0 | 3.680 | 1270.85 | 1613 | 1672 |
| ai-copywriting | 10 | 121 | 0 | 3.815 | 2442.01 | 2660 | 3902 |
| ai-copywriting | 20 | 118 | 0 | 3.729 | 4969.81 | 6589 | 7329 |
| ai-price-advice | 5 | 114 | 0 | 3.684 | 1272.20 | 1429 | 1447 |
| ai-price-advice | 10 | 127 | 0 | 3.968 | 2347.48 | 2550 | 3465 |
| ai-price-advice | 20 | 123 | 0 | 3.830 | 4749.26 | 6685 | 7384 |

- `ai-guide` 在本机 stub/规则下可达约 190–199 RPS；`copywriting`/`price-advice` 受单次 stub 延迟影响约 4 RPS，且延迟随并发累积。没有把它写成 DeepSeek 容量。
- 默认限流的 429 在 8001 实例上保留了审计证据（`ai-guide` 5/10/20 与 `ai-copywriting` 5）；容量组只是补充实验。

### 4.3 缓存开关对比（真实 MySQL/Redis，u=5/10/20）

先运行 cache-on 基线，再以 `CACHE_ENABLED=false` 重启市场 test 实例并运行同一批计划，最后恢复默认。原始数据：`artifacts/jmeter-cache-off/jmeter-baseline.csv`。

| 计划 | 线程 | cache-on RPS | cache-on P95 | cache-off RPS | cache-off P95 | P95 降低 | RPS 提升 |
|---|---:|---:|---:|---:|---:|---:|---:|
| product-list | 5 | 6685.173 | 1 | 1842.454 | 4 | 75.00% | 262.84% |
| product-list | 10 | 12042.936 | 1 | 3723.086 | 3 | 66.67% | 223.47% |
| product-list | 20 | 15870.287 | 2 | 4880.305 | 6 | 66.67% | 225.19% |
| product-search | 5 | 8015.074 | 1 | 2127.293 | 3 | 66.67% | 276.77% |
| product-search | 10 | 11267.141 | 1 | 3399.325 | 3 | 66.67% | 231.45% |
| product-search | 20 | 16525.323 | 2 | 4492.581 | 7 | 71.43% | 267.84% |

- P95 降低 = `(cache-off P95 - cache-on P95) / cache-off P95`；RPS 提升 = `(cache-on RPS - cache-off RPS) / cache-off RPS`。
- 结果说明 Redis 在热数据路径上显著减少了 MySQL 压力；由于本机同一进程、同一网卡、数据量小，不能等同于生产集群的缓存收益。

## 5. Allure 与浏览器 E2E

- 现有交易链路 E2E 真实走“注册 → 发布 → 下单 → 接受 → 订单会话 → 交付 → 确认收货 → 评价 → 通知”，使用系统 Chrome（不下载 Chromium）与 Vite 代理；I4 为它接入 `allure-playwright` 步骤/附件，结果与 API Allure 结果合并。
- 合并结果 71 条：API 70 + E2E 1；HTML 报告 `artifacts/allure-html/index.html` 由本地生成，未纳入 Git（避免提交约 3 MB、800 余个静态文件及附件；CI 上传 Allure 原始结果 artifact）。
- CI 的 `integration` job 增加 Node 22 与 Playwright 安装、Chrome 检查、E2E 执行和 Allure 结果/报告上传；job 数仍为 5，不新增服务器或容器镜像。I4 的 CI 改动已由 [run 51507683967](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683967) 验证通过（全 5 个 job）。
- 本地 `docs/metrics/artifacts/allure-html/` 已生成但未纳入 Git；完整报告可从 Actions artifact 或按本地生成命令获取。

## 6. 复现命令

```powershell
# 基础服务与本地测试服务按 deploy/local/README.md 启动
# 项目一单测
cd market-server
mvn -s ..\.m2repo-settings.xml -B test

# 项目二单测
cd ..\ai-assistant
.\.venv\Scripts\python.exe -m pytest tests -q -p no:cacheprovider

# 项目三全量与 Allure
cd ..
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-tests.ps1 -Suite all

# 前端单测、构建、E2E
cd web-client
npm run type-check
npm run test:unit -- --run
npm run build
npm run test:e2e

# JMeter 24 轮基线（默认限制）
cd ..
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-jmeter-matrix.ps1 `
  -ThreadLevels 5,10,20 -Duration 30 -OutRoot 'docs\metrics\artifacts\jmeter'

# 缓存关闭对比：先以 CACHE_ENABLED=false 重启市场 8081 实例，再执行：
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-jmeter-matrix.ps1 `
  -Plans 'product-list,product-search' -ThreadLevels 5,10,20 -Duration 30 `
  -OutRoot 'docs\metrics\artifacts\jmeter-cache-off'
```

- AI 评测由 `ai-assistant/scripts/` 下的评测脚本用真实 Key 跑出；`docs/metrics/artifacts/ai-eval-baseline.json` 保留每次生成、judge、用时和失败样本。
- 原始 JMeter `.jtl` 体积约 540 MB，已按 `.gitignore` 排除；仓库保留每轮汇总 CSV/JSON 与复现命令。

## 7. 可写入简历的实测结论（限定语必须保留）

以下是可以直接引用、但不能删掉限定语的三条结论：

1. **AI 导购与文案（真实 DeepSeek，固定评测集）**：在 30 条导购 + 10 次复跑 + 20 条文案、共 120 次模型调用（含 60 次 judge）的本地评测中，导购检索 R@1/R@3/R@5 均 100%，复跑 top-1 与商品集合 Jaccard 均 1.0；首 token 均值 0.88 s、P95 1.54 s。该结果来自固定评测集，不是线上用户流量或线上召回率。
2. **缓存与接口压测（本地 24 轮 JMeter）**：商品列表在 20 线程、30 s 下达到 15,870 RPS、P99 3 ms、0 错误；关闭 Redis 缓存后 P95 从 2 ms 升至 6 ms，缓存恢复使 P95 降低 66.7%、RPS 提升 225.2%。这是单机热缓存基线，不代表生产集群或云端 SLA。
3. **可复现工程交付**：market 46、AI 82、API 61 集成 + 9 框架、web 62、Playwright 1、Allure 71；GitHub Actions 保持 5 个 job，其中 `integration` 同时覆盖 MySQL/Redis API 测试与浏览器 E2E；I4 提交已由 [CI run 51507683967](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683967) 全部 5 个 job 验证通过。

不要写成：

- “AI 准确率 100%”或“文案通过率 100%”：导购有 3/30 降级、事实分 4.3/5；文案文本通过 19/20，但价格建议只有 3.05/5、综合通过 10/20。
- “线上用户增长/留存/真实文案采纳率”：当前没有真实用户和埋点。
- “支持高并发/生产 SLA/QPS”：只有单机本机测量，没有独立压测机或生产部署。
- “AI 压测 190 RPS 是 DeepSeek 模型吞吐”：JMeter 的 AI 接口使用 stub；190 RPS 是 FastAPI 测试实例在容量模式下的表现，不是模型服务吞吐。
- “全量 CI 永远通过”：这里只对应 I4 提交 `9ddfe` 的 [run 51507683967](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683967)；I1–I3 的历史绿色 run 不能替代后续提交的验证。

## 8. 原始产物索引

| 产物 | 路径 |
|---|---|
| 真实 AI 评测汇总与逐条结果 | `artifacts/ai-eval-baseline.json` |
| 24 轮默认配额 JMeter 汇总 | `artifacts/jmeter/jmeter-baseline.csv` / `.json` |
| 6 轮缓存关闭 JMeter 汇总 | `artifacts/jmeter-cache-off/jmeter-baseline.csv` / `.json` |
| 9 轮 AI 容量补充 JMeter 汇总 | `artifacts/jmeter-ai-capacity/jmeter-baseline.csv` / `.json` |
| Allure HTML 报告（71 条，本地生成不入库） | `artifacts/allure-html/index.html` |
| 测试/构建验证记录 | `docs/i4-verification.md` |
