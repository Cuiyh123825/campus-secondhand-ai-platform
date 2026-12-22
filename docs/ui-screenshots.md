# 首页界面截图更新记录

更新日期：2026-12-22（Asia/Shanghai）。范围仅限首页展示台的界面截图及其说明，不改变业务接口、路由或数据模型。

## 变更内容

- 用本地最新版本的真实页面截图替换 M5 时使用的四张旧图：`market.png`、`product-detail.png`、`ai-guide.png`、`ai-copywriting.png`。
- 新增三张当前功能截图：`order-detail.png`、`notifications.png`、`admin.png`，对应订单沟通/评价、站内通知和管理员举报处置。
- 首页展示台由四张扩为七张，第一行保留商品列表、商品详情、AI 导购、AI 文案；第二行展示订单、通知和管理员工作台。
- 图片来源均为 `http://127.0.0.1:5173` 本地 dev server，使用本机 Chrome headless 在 1440x1100 视口采集，文件位于 `web-client/src/assets/screenshots/`。

## 截图清单

| 文件 | 页面 | 当前展示的关键内容 |
| --- | --- | --- |
| `market.png` | 商品列表（游客） | 当前在售商品、分类/关键词/排序入口，以及现有商品占位图 |
| `product-detail.png` | 商品详情（游客） | 商品信息、卖家、收藏/留言入口与在售状态 |
| `ai-guide.png` | AI 导购（买家） | 自然语言预算/成色提问、检索到的在售商品和导购回答 |
| `ai-copywriting.png` | AI 文案（买家） | 示例输入、生成结果、参考价建议与套用到发布表单入口 |
| `order-detail.png` | 订单详情（买家） | 订单状态、订单信息、双方会话、已完成订单的互评和信用摘要 |
| `notifications.png` | 通知中心（买家） | 订单接受/面交等站内通知、未读状态和查看订单入口 |
| `admin.png` | 管理员工作台（管理员） | 待处理举报队列、商品/用户举报的驳回与处置入口 |

## 数据与环境

- 截图使用临时演示数据：临时买家、键盘商品及已完成订单、双方 5 星评价、两条待处理举报，以及一条在售台灯商品。截图前先对演示库做了完整备份，路径为 `deploy/local/backups/campus_market-20261222-111731-screenshots-before.sql`；截图完成后已停止演示服务并恢复该备份，截图资产不依赖数据库或本地服务。
- 演示库原先是 M5 schema；启动当前版本时由 Flyway 基线化并执行 V1–V5，截图完成后已恢复备份，未对仓库中的测试库或生产数据做改动。
- 本地演示未配置真实模型密钥时，AI 页面使用 stub 并显示降级提示；`ai-copywriting.png` 中的“降级兜底”提示是该机制的真实页面状态，首页说明已同步注明。

## 验证

- `npm run type-check`：通过。
- `npm run test:unit -- --run`：12 个文件、61 个用例通过。
- `npm run build:pages`：通过；产物包含七张截图资源。
- 用 Playwright 打开 `npm run build:pages` 后的本地 showcase 预览，确认首页 `.home-shots` 中存在 7 张图片，全部加载成功（`naturalWidth=1440`），并检查了 7 张卡片的展示效果。
- 未新增依赖；本地临时采集脚本、令牌状态和验证截图不纳入提交。

## 相关文件

- 首页展示：`web-client/src/views/HomeView.vue`
- 截图资源：`web-client/src/assets/screenshots/`
- 历史 M5 视觉验证：[m5-visualization.md](m5-visualization.md)
