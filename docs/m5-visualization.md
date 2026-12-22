# M5 可视化体验站验证记录

记录日期：2026-12-15（Asia/Shanghai）。本记录对应会话中的 M5 里程碑，前端源码位于 `web-client/`。

## 目标

在不改项目一、项目二接口和数据库结构的前提下，用 Vue 3 搭建统一可视化体验站：本地模式连接 demo 后端，覆盖市集、登录注册、发布/编辑/下架、收藏、留言、AI 导购和 AI 文案；同时为 GitHub Pages 提供不依赖后端的静态作品展示页。

## 视觉改版（去 AI 化）

2026-12-15 根据“界面太有 AI 味、要美观且不失设计感”的反馈，对前端所有页面做了统一重设计，不改变业务接口、路由和交互逻辑：

- 建立新的全局视觉基线：白底、近黑正文、单一深绿主色、浅灰辅助层；使用系统无衬线字体，以字号、字重、细分割线、表格化入口和留白建立层级。
- 去掉装饰性英文眉标、渐变背景、发光/模糊光斑、悬浮卡片、胶带/便签装饰、图标堆叠和大段营销式文案；按钮统一为小圆角实色样式，信息优先。
- 统一覆盖首页、市集、商品详情、发布/编辑、我的商品、我的收藏、登录/注册、AI 导购、AI 文案、项目总览和 404 页面；无图商品统一使用浅灰图片占位加 `ImageOff` 图标。
- 保留并突出真实功能与状态：服务健康状态、在售/已下架、登录后菜单、表单校验、降级/错误提示、SSE 流式输出和上下文提示。
- 视觉证据见下方截图（M5 当时的四张）；2026-12-22 已把首页展示台更新为七张当前页面截图，见 [界面截图更新记录](ui-screenshots.md)。

## 本地联调

启动方式：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-local.ps1
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-market-server.ps1 -Environment demo
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment demo
cd web-client
npm install
npm run dev
```

验证结果：

- MySQL 3306、Redis 6379、项目一 8080、项目二 8000 均正常；`GET /api/products` 在 8080 返回在售商品，`GET /health` 在 8000 返回正常。
- 前端 dev server 在 <http://127.0.0.1:5173> 可访问；Vite 代理把 `/api` 转到 8080、`/ai-api` 转到 8000 的 `/api`、`/ai-health` 转到 8000 的 `/health`。
- 已用无头 Chrome 截图检查首页、市集、项目总览、商品详情、登录、AI 导购、AI 文案页面；登录后的我的商品、我的收藏和商品编辑页也已验证，页面内容与样式均正常。
- 登录/注册页可进入；登录后路由守卫与 token 持久化逻辑由 Vitest 覆盖，真实接口的 401 行为与项目一契约一致。
- AI 导购的流式展示依赖 `meta/delta/done` 事件；后端失败时的 `fallback/error` 事件会被前端转成降级/错误提示。
- 注意：前端 hash 路由的 AI 页面路径是 `/#/ai/guide` 和 `/#/ai/copywriting`（不是 `/ai-guide`）。

截图：

![首页](assets/m5-home.png)

![市集](assets/m5-market.png)

![AI 导购](assets/m5-guide.png)

![AI 文案](assets/m5-copy.png)

![商品详情](assets/m5-detail.png)

![登录](assets/m5-login.png)

![项目总览](assets/m5-projects.png)

## 自动化验证

| 检查 | 结果 |
| --- | --- |
| `npm run type-check` | 通过 |
| `npm run test:unit` | 4 个文件、29 个用例全部通过 |
| `npm run build` | 通过，1661 个模块，主 bundle 约 134.7KB（gzip 51.5KB） |
| `npm run build:pages` | 通过，showcase 构建生成到 `dist/` |
| 前端 Vitest 覆盖 | HTTP 客户端/401、SSE 帧解析、auth store、表单校验 |

全仓库验证口径：项目一 42、项目二 41、项目三 45、前端 29，共 **157** 个自动化用例。GitHub Actions CI 的 `web-client` job 运行 type-check、29 个 Vitest 和普通构建；项目三 CI 仍只跑不依赖外部服务的单测。

## GitHub Pages

- 工作流：`.github/workflows/pages.yml`；静态构建命令 `npm ci && npm run build:pages`，产物为 `web-client/dist`。
- 目标站点：<https://cuiyh123825.github.io/campus-secondhand-ai-platform/>。
- 静态构建已在本地 `vite preview --mode showcase` 验证：站点位于 `/campus-secondhand-ai-platform/` 子路径，首页 200，访问 `#/market` 会被守卫重定向回首页（showcase 不调用后端）。
- showcase 模式（`VITE_SHOWCASE=1`）基础路径为 `/campus-secondhand-ai-platform/`，使用 hash 路由；只允许首页与项目总览，其他路由回到首页；使用演示商品和演示统计数据，不发起 API 请求。
- 权限边界：GitHub Pages 只托管静态前端，不代理项目一/项目二，因此线上站点展示的是作品说明与演示界面，完整互动需按 README 在本机启动 demo 服务。
- 验证时仓库的 Pages 尚未启用（GitHub Pages API 返回 404）；随后在仓库中把 Pages 的 **Build and deployment / Source** 设为 **GitHub Actions**（`build_type=workflow`）。`.github/workflows/pages.yml` 在推送 `main` 后自动构建并部署静态站点。

showcase 静态首页：

![Showcase 首页](assets/m5-showcase-home.png)

## 线上部署验证

- 首次 Pages 部署验证（视觉改版前，commit `6c8ed80`）：工作流 run `49517919917` 成功，站点 <https://cuiyh123825.github.io/campus-secondhand-ai-platform/> 返回 HTTP 200，当时页面标题为“校园二手集市 · 让闲置遇见下一位同学”，入口 JS 资源返回 HTTP 200；线上首页渲染与本地 `build:pages` 一致。
- 同一提交的 CI run `49517920068` 成功，4 个 job 全绿。
- GitHub Pages 只托管静态 showcase；本地完整 demo 的运行方式见 [README](../README.md) 和 [本地脚本说明](../deploy/local/README.md)。

### 视觉改版后再次验证（commit `4308b54`）

- CI run [49523726928](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/49523726928) 成功，4 个 job 全绿；Pages run [49523727141](https://github.com/Cuiyh123825/campus-secondhand-ai-platform/actions/runs/49523727141) 成功。
- 线上站点返回 HTTP 200，页面标题为“校园二手交易平台”；入口资源 `/assets/index-bKfFijr7.js` 和 `/assets/index-COUHbDNC.css` 均返回 HTTP 200。
- 无头 Chrome 渲染线上首页确认已切换到新视觉；首页右侧的展示截图使用更新后的商品列表页面，视觉改版在本地构建与线上站点一致。

- 安全：`deploy/env/local/`、真实 DeepSeek Key、数据库密码不进入构建；`.env.showcase` 只包含站点模式和基础路径等非敏感配置。

## 结论

M5 的本地前端功能、单测、两种构建、本地页面验证和 GitHub Pages 线上部署验证均已完成；2026-12-15 完成“去 AI 化”视觉改版，改版提交 `4308b54` 的 CI 与 Pages 工作流均通过，线上站点已使用新视觉。GitHub Pages 已启用（Source=GitHub Actions），线上站点可访问。后续文档或前端变更仍由 Pages 工作流自动部署，结果以最新一次 GitHub Actions 的 Pages 工作流为准。
