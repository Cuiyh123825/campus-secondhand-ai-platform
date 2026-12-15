export interface ProjectCardData {
  key: string
  name: string
  description: string
  tech: string[]
  repoPath: string
  stats: Array<{ label: string; value: string }>
}

export const projectStats = {
  market: 42,
  ai: 41,
  api: 45,
  web: 29,
  total: 157,
  ciJobs: 4,
  projects: 3,
} as const

export const projectCards: ProjectCardData[] = [
  {
    key: 'market',
    name: '校园二手闲置交易平台',
    description:
      'Spring Boot 商品与交易后端，覆盖注册登录、商品发布与上下架、分类检索、收藏、留言、敏感词过滤和 Redis 缓存。',
    tech: ['Spring Boot 3', 'MyBatis-Plus', 'MySQL', 'Redis', 'JWT', 'DFA', 'Knife4j'],
    repoPath: 'market-server',
    stats: [{ label: '项测试', value: '42' }],
  },
  {
    key: 'ai',
    name: '二手交易 AI 智能导购与商品文案助手',
    description:
      'FastAPI 服务，基于规则检索和 DeepSeek 提供找货与商品文案生成，支持 SSE 流式返回和超时降级。',
    tech: ['FastAPI', 'DeepSeek', 'MySQL', 'Redis', 'SSE', 'Pydantic'],
    repoPath: 'ai-assistant',
    stats: [{ label: '项测试', value: '41' }],
  },
  {
    key: 'api',
    name: 'Web 与 AI 接口自动化测试框架',
    description:
      'Pytest 接口自动化框架，使用 YAML 数据驱动、JSON Schema、PyMySQL 落库断言、Allure 报告和 JMeter 压测计划。',
    tech: ['Pytest', 'Allure', 'JSON Schema', 'PyMySQL', 'JMeter', 'GitHub Actions'],
    repoPath: 'api-testing',
    stats: [{ label: '项测试', value: '45' }],
  },
]

export const localRunSteps = [
  {
    title: '准备本地基础设施',
    detail: '执行 deploy/local/start-local.ps1 启动 MySQL 3306 与 Redis 6379；演示库使用 campus_market。',
  },
  {
    title: '启动市场后端',
    detail: '执行 deploy/local/run-market-server.ps1 -Environment demo，登录、商品、收藏、留言接口运行在 8080。',
  },
  {
    title: '启动 AI 服务',
    detail: '在未提交的本地环境文件填入 DeepSeek Key，再执行 deploy/local/run-ai-assistant.ps1 -Environment demo，服务运行在 8000。',
  },
  {
    title: '启动可视化前端',
    detail: '在 web-client 目录执行 npm install 和 npm run dev，打开 http://127.0.0.1:5173。',
  },
]
