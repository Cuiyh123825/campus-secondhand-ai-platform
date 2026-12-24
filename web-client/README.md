# 可视化体验站（web-client）

三个子项目之上的统一前端展示层。它不重新实现业务，而是通过项目一、项目二的真实接口，把“浏览闲置 → 收藏/留言 → 发布 → 下单/面交 → AI 导购/文案”串成一条可演示的完整路径，并提供一个说明三个项目如何协同的项目总览。

![可视化体验站首页](../docs/assets/m5-home.png)

## 能做什么

- **校园市集**：分页列表、分类筛选、关键词模糊搜索、最新/价格排序、在售/售罄状态、收藏数、详情查看。
- **账号与发布**：注册、登录、JWT 持久化、路由守卫、401 自动回登录页；登录后发布、编辑、上架/下架、删除自己的商品；发布/编辑页可上传 3MB 内的商品封面并回填。
- **互动**：收藏/取消收藏、收藏列表、商品留言树、对根留言或子回复回复、回复对象昵称展示。
- **交易与通知**：买家发起订单、卖家接受/拒绝、双方取消、面交/完成确认、管理员兜底接口的前端入口（按后端返回的 allowedActions 渲染）；订单会话、站内通知列表和未读数。管理员登录后可从导航进入管理员运营页，处理举报、禁用/恢复用户并查看审计日志。
- **AI 导购**：自然语言输入（预算、用途、成色、关键词），SSE 流式输出，展示匹配商品卡片、降级/中断提示、会话状态。
- **AI 文案与定价**：按名称、成色、入手价、分类、关键词生成标题/描述/参考价，可带入发布表单；商品表单提供 AI 辅助定价，展示参考区间、样本范围、降级原因，且不自动保存。
- **项目总览**：三个子项目、技术栈、测试与 CI 数字、请求链路、运行步骤和仓库链接。
- **静态展示模式**：GitHub Pages 上仅提供首页与项目总览，使用明确标注的演示数据，不调用任何后端接口。

## 技术栈

Vue 3、Vite 6、TypeScript 5.6、Pinia、Vue Router、Vitest、jsdom、lucide-vue-next；样式为自定义 CSS，不依赖 UI 组件库。

## 视觉设计

页面采用克制的编辑型界面：白底、近黑正文、单一深绿主色和浅灰辅助面；系统无衬线字体，通过字号、字重、细线和留白组织信息，不堆叠装饰效果。界面避免渐变、发光光斑、悬浮卡片、装饰性英文眉标和大段营销文案；按钮为小圆角实色样式，无图商品使用浅灰占位与 `ImageOff` 图标。详情、发布、收藏、AI 导购、AI 文案、404 等页面与首页、市集保持同一套视觉 token 和组件结构。当前首页截图见 [界面截图更新记录](../docs/ui-screenshots.md)，历史 M5 截图见 [M5 验证记录](../docs/m5-visualization.md)。

## 页面路由

| 路由 | 页面 | 数据来源 |
| --- | --- | --- |
| `/#/` | 首页 | 本地模式调项目一；showcase 模式用演示数据 |
| `/#/market` | 校园市集 | `GET /api/products`、`GET /api/categories` |
| `/#/products/:id` | 商品详情 | `GET /api/products/:id` |
| `/#/products/new` | 发布商品 | 登录后可访问 |
| `/#/products/:id/edit` | 编辑商品 | 登录后且为商品所有者 |
| `/#/mine` | 我的商品 | `GET /api/products/mine` |
| `/#/favorites` | 我的收藏 | `GET /api/favorites` |
| `/#/orders` | 我买到的 | `GET /api/orders?role=buyer` |
| `/#/sales` | 我卖出的 | `GET /api/orders?role=seller` |
| `/#/orders/:id` | 订单详情/会话 | `GET /api/orders/:id`、`GET/POST /api/orders/:id/messages` |
| `/#/notifications` | 站内通知 | `GET /api/notifications` |
| `/#/ai/guide` | AI 导购 | `POST /api/ai/guide`（SSE） |
| `/#/ai/copywriting` | AI 文案 | `POST /api/ai/copywriting`；商品表单另调 `POST /api/ai/price-advice` |
| `/#/projects` | 项目总览 | 本地数据 |
| `/#/login`、`/#/register` | 登录/注册 | `POST /api/auth/*` |

## 本地运行

先启动 MySQL/Redis、项目一 demo（8080）和项目二 demo（8000），再启动前端。以下命令在仓库根目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\deploy\local\start-local.ps1
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-market-server.ps1 -Environment demo
powershell -ExecutionPolicy Bypass -File .\deploy\local\run-ai-assistant.ps1 -Environment demo

cd web-client
npm install
npm run dev
```

浏览器打开 <http://127.0.0.1:5173>。开发服务器通过 Vite 代理把 `/api` 转发到 `http://127.0.0.1:8080`，把 `/ai-api` 转发到项目二的 `/api`，把 `/ai-health` 转发到 `/health`，因此不需要修改后端 CORS 配置。真实 DeepSeek Key 仍只放在未提交的 `deploy/env/local/ai-assistant-demo.env` 中。

## 测试与构建

```powershell
npm run type-check
npm run test:unit
npm run build
npm run build:pages
# 浏览器 E2E：先启动真实市场/AI 测试服务（8081/8001）
npm run test:e2e
```

- `test:unit`：62 个 Vitest 用例，覆盖 HTTP 客户端/401 处理、SSE 帧解析、请求号错误提示、登录状态、表单校验、图片上传入口、订单/通知/订单会话、AI 定价、AI 议价、完成订单评价与信用、评价权限边界、管理员举报处置与用户禁用，以及订单详情路由 props 传递回归。
- `test:e2e`：1 个 Playwright 用例，使用本机 Chrome（`channel: 'chrome'`，不下载浏览器）和 Vite 代理，走通“注册→发布→下单→接单→订单会话→交付→确认收货→评价→通知”。E2E 需要真实市场测试服务在 8081、AI 测试服务在 8001；测试用商品和用户由用例自行创建。先按根目录 [deploy/local/README.md](../deploy/local/README.md) 启动 test 环境的 MySQL/Redis/market/ai-stub/AI 服务，再运行本命令；测试结束时 Playwright 会自动关闭自己启动的 Vite。
- `build`：普通本地构建到 `dist/`。
- `build:pages`：showcase 静态构建，`VITE_SHOWCASE=1`，基础路径 `/campus-secondhand-ai-platform/`，路由使用 hash 模式。
- 首页展示台的当前截图保存于 `src/assets/screenshots/`，清单与数据说明见 [界面截图更新记录](../docs/ui-screenshots.md)；`docs/assets/` 保留历史 M5 证据图。

## GitHub Pages

- 工作流：`.github/workflows/pages.yml`（push `main` 或手动 `workflow_dispatch`）。
- 构建命令：`npm ci && npm run build:pages`，发布 `web-client/dist`。
- 目标地址：<https://cuiyh123825.github.io/campus-secondhand-ai-platform/>。
- Pages 已在仓库 `Settings → Pages` 启用（**Build and deployment / Source** = **GitHub Actions**），推送 `main` 后工作流自动部署。
- showcase 模式只允许首页与项目总览路由，其他路由会回到首页；商品卡片与统计数字为演示数据，不会把本地环境文件或 Key 带进静态产物。

## 代码结构

```text
web-client/
├─ src/
│  ├─ components/   # 顶栏、页脚、商品卡片、状态面板、留言树、认证表单等
│  ├─ composables/  # 服务健康检查
│  ├─ config/       # 运行模式与 API 基址
│  ├─ data/         # 项目总览的演示数据与统计
│  ├─ router/       # hash 路由与登录/showcase 守卫
│  ├─ services/     # fetch 封装、SSE 解析、项目一/二 API
│  ├─ stores/       # auth、toast
│  ├─ styles/       # 全局 token 与组件样式
│  ├─ types/        # API 与 UI 类型
│  ├─ utils/        # 格式化、校验
│  └─ views/        # 页面
├─ tests/           # Vitest 单测
├─ e2e/             # Playwright 浏览器端到端测试
├─ playwright.config.ts
└─ vite.config.ts   # 端口、代理、base、mode
```

前端只做展示与操作入口：不含在线支付或担保交易；I1 已提供订单、站内通知和订单维度的会话，I2 新增卖家议价面板与完成订单评价/信用入口，I3 新增管理员运营页（举报队列、用户禁用、审计日志），I4 新增商品图片上传、AI 文案回填发布页，以及失败提示中的请求号展示。议价话术由用户确认后手动发送，不自动下单或发送；评价不改变订单状态。静态 Pages 站点不托管 Spring Boot/FastAPI 后端，订单等完整业务需要本地启动服务。

更多说明见 [M5 可视化验证记录](../docs/m5-visualization.md)、[I1 验证记录](../docs/i1-verification.md)、[I2 验证记录](../docs/i2-verification.md)、[I4 验证记录](../docs/i4-verification.md) 和 [总体架构](../docs/architecture.md)。
