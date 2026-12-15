# 项目三 JMeter 压测计划

三个计划都在 `api-testing/perf`，结果默认写入 `.tmp/jmeter`（不提交）。

| 计划 | 目标 | 默认并发 | 说明 |
| --- | --- | --- | --- |
| `product-list.jmx` | `GET /api/products?page=1&size=20` | 10 线程 | 公开商品列表，缓存热路径 |
| `product-search.jmx` | `GET /api/products?keyword=bicycle` | 10 线程 | 关键词模糊搜索 |
| `ai-guide.jmx` | `POST /api/ai/guide` | 5 线程 | `stream=false`，目标为使用 stub 的测试实例，不压真实模型 |

## 运行

先完成本地环境准备，启动 MySQL/Redis、项目一 test 实例（8081）、项目二 test 实例（8001）和 stub（9000）。在仓库根目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\api-testing\scripts\run-jmeter.ps1 -Plan all -Threads 1 -Rampup 1 -Duration 1
```

参数：

- `-Plan all|product-list|product-search|ai-guide`
- `-Threads`、`-Rampup`、`-Duration`：线程数、爬坡秒数、持续秒数
- `-HostName`：目标主机，默认 `localhost`
- `-P1Port`、`-P2Port`：项目一/项目二端口，默认 8081/8001
- `-OutDir`：相对仓库根目录的结果目录，默认 `.tmp/jmeter`

本地验证只做 **1 线程、1 秒冒烟**，用于确认计划能执行、请求没有错误；正式性能结论必须在服务器（M4）上按数据量、并发阶梯、缓存开关和索引对比分别记录。

## Windows 启动器注意

`jmeter.bat` 在部分 Windows shell 中会把 `-Jhost=127.0.0.1` 这类点分主机值拆开，报 `Unknown arg: .0.0.1`。Runner 默认使用 `localhost`；在服务器上从本机执行 JMeter 时也应优先使用 `localhost`（即在服务器上运行 JMeter，再压本机端口）。PowerShell 传参时请把属性拼成完整字符串，例如 `"-Jport=$port"`，不要写成 `-Jport=$run.port`。

## 结果

每个计划生成 `<plan>.jtl`。JMeter 控制台会输出类似：

```text
summary =    194 in 00:00:01 =  188.9/s Avg: 3 Min: 2 Max: 51 Err: 0 (0.00%)
```

这些数字仅代表本地冒烟环境与 stub；不能写成正式性能提升数据。
