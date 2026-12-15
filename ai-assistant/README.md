# 项目二：二手交易 AI 智能导购与商品文案助手

FastAPI + DeepSeek（OpenAI 兼容接口）+ MySQL（只读）+ Redis + SSE。

## 当前状态：M0 脚手架

- 已提供：配置类、`GET /health`、健康检查单测。
- 待实现（M2）：文案生成、规则检索/简化 RAG 导购、SSE 流式、Redis 对话上下文、敏感词过滤与热刷新、模型超时降级、stub 大模型服务与专项测试。

## 单元测试（不连接 MySQL/Redis/DeepSeek）

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pytest
```

## 本地运行

本地 MySQL/Redis 已安装在 `D:\python\Project`，先执行 `deploy/local/start-local.ps1`，再使用 `deploy/env/local/ai-assistant-demo.env` 或 `ai-assistant-test.env` 启动服务。无 Key 的本地模型测试使用 stub，环境映射见 [本地环境说明](../deploy/local/README.md)。

## 服务器运行

环境变量见 [部署环境模板](../deploy/env/ai-assistant.env.example)。`LLM_API_KEY` 只放在服务器环境文件或密钥管理器中，不提交仓库、不写入日志/测试报告。
