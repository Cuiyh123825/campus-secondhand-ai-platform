# M3 项目三本机验证记录

日期：2026-12-15

环境：Windows、Python 3.13.1、pytest 8.3.4、MySQL 8.0.46、Redis 5.0.14.1、Apache JMeter 5.6.3、Allure 2.32.0；项目一 test 实例为 `:8081`、库 `campus_market_it`、Redis DB1；项目二 test 实例为 `:8001`、库 `campus_market_it`、Redis DB1；模型为本地 stub `:9000`。

## 全量自动化测试

在仓库根目录启动 MySQL/Redis、项目一/项目二 test 实例和 stub 后执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-tests.ps1 -Suite all
```

结果：`45 passed in 10.05s`，`rootdir` 为 `api-testing`，`configfile` 为 `pytest.ini`。

- 框架单元测试 9 个：配置加载/环境覆盖/必填校验、SSE 解析、日志脱敏、DBClient 在连接前拒绝演示库；
- P1 集成测试 18 个：认证与 JWT、参数校验、商品生命周期与权限、收藏幂等与流水、留言扁平化/树结构、敏感词后台与 DFA 即时拦截；
- P2 集成测试 18 个：健康检查、参数校验、文案正常/敏感词/模型错误/坏 JSON 重试/超时降级、导购无结果/敏感词/正常/SSE 事件、首字前降级、中途断开降级。

Allure 结果 45 条，报告生成于 `.tmp/allure-report/index.html`（`.tmp` 已被忽略，未提交）。

## JMeter 本地冒烟

启动项目一 test（8081）、项目二 test（8001）和 stub（9000）后，在仓库根目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-jmeter.ps1 -Plan all -Threads 1 -Rampup 1 -Duration 3
```

本地使用一条临时在售自行车商品验证 AI 导购的商品检索 + stub 模型路径：

| 计划 | 样本数 | 平均响应 | 最大响应 | 错误率 |
| --- | ---: | ---: | ---: | ---: |
| 商品列表 | 992 | 2 ms | 46 ms | 0% |
| 关键词搜索 | 1350 | 1 ms | 56 ms | 0% |
| AI 导购（非流式，stub） | 9 | 349 ms | 397 ms | 0% |

这些数字只用于确认 JMeter 计划可执行、请求链路通、测试实例可正常响应；**不是正式性能提升数据**。正式并发、缓存开关、索引对比、服务器资源监控和真实 DeepSeek 低并发验收留待 M4。

## 清理与限制

- 验证后测试库恢复为：测试用户 0、商品 0、收藏 0、留言 0、管理员 1、基础敏感词 8；Redis DB1 已清空（DBSIZE=0）。
- 项目一/项目二 test 实例与 stub 均已停止（8081/8001/9000 无监听）；MySQL/Redis 基础服务保留运行。
- 本地 JMeter 使用 stub 与单线程；真实模型超时、服务器网络、systemd 与正式压力数据未在本机验证。
- Gitee Actions 模板已提交到 `.gitee/workflows/api-testing.yml`，但仓库尚无远端、未实际执行，标记为待验证。
- 本记录不替代 M4 服务器验收。
