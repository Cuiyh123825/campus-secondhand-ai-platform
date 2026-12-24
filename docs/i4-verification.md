# I4 验证记录：图片上传、文案回填与请求追踪

验证日期：2026-12-24（Asia/Shanghai）。I4 本轮功能与本地实测基线完成；生产化边界与 CI 远端结果见下文。

## 已实现

- **商品图片上传**：`market-server` 新增 `POST /api/files`（兼容别名 `POST /api/files/images`），仅允许登录用户提交 `multipart/form-data` 字段 `file`。单文件上限 3MB，按文件内容识别 JPEG/PNG/WebP，不信任客户端声明的 MIME；拒绝空文件、伪造 MIME、超限和带目录的文件名。保存名为 `UUID.<ext>`，只写入本机 `market.upload.dir`（默认 `uploads`），不写数据库；上传目录已加入 `.gitignore`。
- **受控读取**：`GET /api/files/{name}` 公开读取，但 `name` 必须匹配 `[a-f0-9]{32}\.(jpg|png|webp)`；控制器再次规范化路径并确认 `Files.isRegularFile`。没有暴露裸目录，计划中的 `/uploads/images/**` 用受控读取路由承接，以避免目录穿越和任意文件读取。超过 Spring multipart 限制时返回 400，不落到 500。
- **前端上传入口**：发布/编辑商品页可选取图片并上传，上传成功后把返回 URL 写入 `coverImage`；后端图片 URL 可通过详情和商品列表展示。上传接口受 JWT 保护。
- **AI 文案回填发布页**：AI 文案结果通过路由 query 把标题、描述、分类、成色和中间价带入 `/products/new`；用户仍可继续修改字段并上传封面。没有“自动发布”按钮，也不会在用户确认前写入商品。价格区间使用文案结果的中值，分类为空时不伪造分类。
- **X-Request-Id**：市场后端 Servlet Filter 接受合法外部 ID（`[A-Za-z0-9._-]{8,64}`）或生成 32 位十六进制 ID，写回响应头并进入 MDC/日志；AI FastAPI 中间件做同一边界处理。前端每个 `apiRequest` 生成/携带 `X-Request-Id`，SSE 请求也携带；`ApiError` 保存 `requestId`，失败提示以“（请求号 <id>）”结尾，便于按日志定位。
- **上传与追踪测试**：`api-testing/tests/integration/test_i4_extras.py` 共 9 个用例，覆盖未登录拒绝、别名入口、空文件、3MB 超限、伪造 MIME、路径穿越文件名、有效上传后公开读取及商品封面落库、市场/ AI 请求号回传。
- **Allure + Playwright**：`web-client` 接入 `allure-playwright`，所有 E2E 步骤与附件进入 Allure 结果；本地用 `allure generate` 合并 API 与 E2E 结果生成 HTML 报告（HTML 为本机生成物，不入库；CI 上传原始结果 artifact）。CI 的 `integration` job 增加 Node 22、Playwright Chromium、E2E 执行，并分别上传 API 与 E2E 的 Allure 原始结果；远端 [run 51507683967](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683967) 全部 5 个 job 通过，其中 integration job 包含 E2E。

## 本地验证结果

| 检查 | 结果 |
| --- | --- |
| 项目一单元测试 `mvn -B test` | 46 passed（7.93 s） |
| 项目二单元测试 `pytest tests -q -p no:cacheprovider` | 82 passed（1.28 s） |
| 项目三全量 `run-tests.ps1 -Suite all` | 70 passed（61 集成 + 9 框架，16.08 s） |
| 前端 `npm run type-check` | passed |
| 前端 `npm run test:unit -- --run` | 62 passed（12 个文件） |
| 前端 `npm run build` | passed（3.68 s，71 个文件） |
| Playwright E2E `npm run test:e2e` | 1 passed（9.8 s，系统 Chrome + 真实本地服务） |
| Allure 合并报告 | 71 条（70 API + 1 E2E） |
| 真实 DeepSeek 评测 | 30 导购 + 10 复跑 + 20 文案；详见 [实测基线](metrics/baseline.md) |
| JMeter 基线 | 24 轮默认配额 + 6 轮缓存关闭 + 9 轮 AI 容量补充；详见 [实测基线](metrics/baseline.md) |
| GitHub Actions CI | [run 51507683967](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683967) 全 5 个 job 通过（含 `integration` 的 API 集成与浏览器 E2E） |
| GitHub Pages | [run 51507683925](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/51507683925) 通过；线上已核对 260 项测试、70 项 API 测试 |

## 真实场景边界

- 上传文件保存在本机磁盘，未接入对象存储、CDN、病毒扫描、图片内容审核、自动清理或用户存储配额；上传成功只代表文件可读，不代表通过了业务审核。
- Allure 合并 HTML 是本地产物，不纳入仓库；CI 上传 API/E2E 原始结果，尚未在 Actions 中运行 Allure CLI 合并生成 HTML。
- JMeter 是单机联合测量，AI 接口使用本地 stub；AI 评测使用固定评测集和固定 rubric judge，不能表述为线上用户流量、线上召回率、生产 SLA 或真实文案采纳率。
- 交易仍仅支持线下面交和状态记录，不接在线支付/担保交易；未执行容器化或云部署；未创建简历文件。

## 未纳入本轮或后续项

- 图片存储治理、上传配额与内容安全；对象存储替换。
- CI 内生成合并 Allure HTML（当前 CI 仍只上传原始结果 artifact）。
- 自动化的线上 LLM 语义评测、真实用户文案采纳率、用户增长或留存指标。
- 生产级压测环境、独立压测机、生产容量规划与真实云主机部署（需用户提供主机、域名、证书和密钥）。
