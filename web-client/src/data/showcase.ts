export interface ProjectCardData {
  key: string
  name: string
  description: string
  tech: string[]
  repoPath: string
  stats: Array<{ label: string; value: string }>
}

export const projectStats = {
  market: 46,
  ai: 82,
  api: 70,
  web: 62,
  total: 260,
  ciJobs: 5,
  projects: 3,
} as const

export const projectCards: ProjectCardData[] = [
  {
    key: 'market',
    name: '校园二手闲置交易平台',
    description:
      'Spring Boot 商品与交易后端，覆盖注册登录、商品发布与上下架、图片上传、分类检索、收藏、留言、订单、通知、管理员兜底、敏感词过滤、Redis 缓存和 X-Request-Id 链路标识；I2 增加完成订单评价与信用摘要，I3 增加举报、用户禁用和管理员审计。',
    tech: ['Spring Boot 3', 'MyBatis-Plus', 'MySQL', 'Redis', 'JWT', 'DFA', 'Flyway', 'Knife4j'],
    repoPath: 'market-server',
    stats: [{ label: '项测试', value: '46' }],
  },
  {
    key: 'ai',
    name: '二手交易 AI 智能导购与商品文案助手',
    description:
      'FastAPI 服务，提供 JWT 鉴权、规则找货、文案生成、价格建议与卖家议价助手，支持 SSE 流式返回、超时降级和用户隔离上下文。',
    tech: ['FastAPI', 'DeepSeek', 'MySQL', 'Redis', 'SSE', 'JWT', 'Pydantic'],
    repoPath: 'ai-assistant',
    stats: [{ label: '项测试', value: '82' }],
  },
  {
    key: 'api',
    name: 'Web 与 AI 接口自动化测试框架',
    description:
      'Pytest 接口自动化框架，覆盖商品、订单、通知、评价、信用、举报、审计、AI 鉴权/定价/议价/SSE，使用 YAML 数据驱动、JSON Schema、PyMySQL 落库断言、Allure 报告和 8 组件 JMeter 压测计划。',
    tech: ['Pytest', 'Allure', 'JSON Schema', 'PyMySQL', 'JMeter', 'MySQL', 'Redis', 'GitHub Actions'],
    repoPath: 'api-testing',
    stats: [{ label: '项测试', value: '70' }],
  },
]

export const localRunSteps = [
  {
    title: '准备本地基础设施',
    detail: '执行 deploy/local/start-local.ps1 启动 MySQL 3306 与 Redis 6379；演示库使用 campus_market。',
  },
  {
    title: '启动市场后端',
    detail: '执行 deploy/local/run-market-server.ps1 -Environment demo，登录、商品、收藏、留言、订单和通知接口运行在 8080，Flyway 自动建表。',
  },
  {
    title: '启动 AI 服务',
    detail: '在未提交的本地环境文件填入 DeepSeek Key 和与市场一致的 JWT_SECRET，再执行 deploy/local/run-ai-assistant.ps1 -Environment demo，服务运行在 8000。',
  },
  {
    title: '启动可视化前端',
    detail: '在 web-client 目录执行 npm install 和 npm run dev，打开 http://127.0.0.1:5173。',
  },
]
