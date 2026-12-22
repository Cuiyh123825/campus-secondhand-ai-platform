# I3 验证记录：举报、处置、审计与备份恢复

验证日期：2026-12-21；2026-12-22 补充本机 MySQL 备份/恢复验证。I3 本轮的本机运营基础能力与部署准备已完成；不代表生产级部署或自动运维。项目不采用容器化部署，真实云部署未开始。

## 已实现

- **Flyway V5**：`market-server/src/main/resources/db/migration/V5__reports_audit_and_user_disable.sql` 增加 `user.disabled`、`trade_report`、`admin_audit_log`。举报表按“举报人 + 目标类型 + 目标 ID”唯一，记录 `OPEN`/`RESOLVED`/`DISMISSED`、处置动作、说明与处理时间；审计表记录管理员动作、目标与说明。
- **举报接口**：登录用户可 `POST /api/reports` 举报 `PRODUCT` 或 `USER`；不能举报自己，目标不存在返回 404，重复举报返回 40901；举报人匿名信息不向公开接口暴露。
- **管理员处置**：`GET /api/admin/reports` 查看举报，`POST /api/admin/reports/{id}/resolve` 可 `DISMISS`、`TAKE_DOWN_PRODUCT` 或 `DISABLE_USER`；已处理举报重复处置返回 40901。下架只允许 `ON_SALE` 商品，成功后写入 `OFF_SHELF` 并使详情/列表缓存失效。
- **用户禁用**：`GET /api/admin/users`、`POST /api/admin/users/{id}/disable`、`POST /api/admin/users/{id}/enable`。管理员不能禁用自己或其他管理员；禁用后登录返回 401，已签发 token 也不能继续访问。恢复后可重新登录。
- **审计日志**：举报处置、用户禁用/恢复均写入 `admin_audit_log`，可通过 `GET /api/admin/audit-logs` 分页查询。
- **管理员前端**：`web-client/src/views/AdminView.vue` 提供举报队列、用户禁用/恢复和审计日志三个页签；举报处置带确认与可选处理说明，用户禁用/恢复与举报处置调用真实后端接口。路由 `/admin` 同时要求登录且当前用户角色为 `ADMIN`，非管理员不会看到入口；浏览器直接访问时由路由守卫拦回首页。`tests/admin.spec.ts` 覆盖举报下架和禁用用户的交互。
- **集成测试**：新增 `api-testing/tests/integration/test_i3_reports.py`，覆盖商品举报→下架→审计、用户举报→禁用→旧 token 失效→恢复、重复举报、无效目标、自举报、未登录与非管理员访问；测试清理逻辑删除举报及相关审计记录。
- **本机备份/恢复**：新增 `deploy/local/backup-db.ps1` 与 `restore-db.ps1`，使用本地 MySQL root 客户端配置做逻辑备份，备份包含完整数据库重建语句，恢复前要求同时停止连接该库的应用并显式传 `-Force`。在临时库 `campus_market_backup_test` 上验证：插入 `original` → 备份 → 修改并追加数据 → 恢复 → 查询只剩恢复后的 `original`，随后删除临时库。

## 验证结果

| 检查 | 结果 |
| --- | --- |
| 项目一单元测试 `mvn -B test` | 46 passed |
| 项目二单元测试 | 82 passed |
| 项目三集成测试 | 52 passed |
| 项目三框架单测 | 9 passed |
| 前端 `npm run type-check` | passed |
| 前端 `npm run test:unit -- --run` | 61 passed（12 个文件） |
| 前端 `npm run build` | passed |
| 本机 MySQL 备份/恢复脚本 | 临时库备份后修改再恢复，校验数据回到备份时刻 |

本轮先在现有测试库增量应用 Flyway V5，验证 52 个集成测试；随后清空本地测试库 `campus_market_it`，在全新空库上启动项目一，由 Flyway 顺序应用 V1–V5，写入分类 6 条、基础敏感词 8 条和管理员账号，再运行完整 API 集成测试，结果为 52 passed（22.87s）。因此“全新空库 V1–V5”路径已实际验证。I1 阶段的全新空库 V1–V3 验证见 [I1 验证记录](i1-verification.md)，I2 的 V4 增量验证见 [I2 验证记录](i2-verification.md)。

## 真实场景边界

- 举报、处置和审计使用本地 MySQL/Redis、真实 HTTP 接口和测试数据；不是生产运营验证。
- 商品下架不删除商品历史；用户禁用保留其历史订单、评价和审计记录，仅阻止登录和鉴权访问。
- 仍不接在线支付、担保交易或资金托管；管理员处置不会改变已完成订单的评价或资金状态。
- GitHub Actions 的 `integration` job 已扩展到 52 个集成测试，但远端运行结果仍需以 Actions 页面为准。

## 未纳入本轮或后续项

- 争议处理的完整状态流转与评价申诉；本轮已提供举报、管理员处置、用户禁用/恢复和审计日志。
- 手动备份/恢复已完成；自动调度、异地复制、加密和保留策略未做。
- 项目不采用容器化部署；未获得用户明确提供的主机、域名、证书和密钥前，不执行真实云后端部署。
- I2 的 Playwright 浏览器 E2E 与商品事实校验场景已完成，见 [I2 验证记录](i2-verification.md)。
