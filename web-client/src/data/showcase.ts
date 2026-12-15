import type { Condition, ProductSummary } from '@/types/api'

export interface ProjectCardData {
  key: string
  index: string
  name: string
  tagline: string
  description: string
  tech: string[]
  repoPath: string
  accent: 'green' | 'amber' | 'blue'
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
    index: '01',
    name: '校园二手闲置交易平台',
    tagline: '后端业务核心',
    description:
      '面向校园场景的二手交易与信息发布平台，覆盖注册登录、商品上下架、分类检索、收藏、留言树、敏感词过滤与高频列表缓存。',
    tech: ['Spring Boot 3', 'MyBatis-Plus', 'MySQL', 'Redis', 'JWT', 'DFA', 'Knife4j'],
    repoPath: 'market-server',
    accent: 'green',
    stats: [
      { label: '单元测试', value: '42' },
      { label: '缓存', value: '详情 + 列表' },
    ],
  },
  {
    key: 'ai',
    index: '02',
    name: '二手交易 AI 智能导购与文案助手',
    tagline: '轻量 AI 能力',
    description:
      '不依赖向量库与本地 GPU：规则提取预算/成色/分类，先从 MySQL 检索在售商品，再拼 Prompt 调用大模型，以 SSE 流式返回推荐与文案。',
    tech: ['FastAPI', 'DeepSeek', 'MySQL', 'Redis', 'SSE', 'Pydantic'],
    repoPath: 'ai-assistant',
    accent: 'amber',
    stats: [
      { label: '单元测试', value: '41' },
      { label: '降级', value: '规则检索兜底' },
    ],
  },
  {
    key: 'api',
    index: '03',
    name: 'Web 与 AI 接口自动化测试框架',
    tagline: '质量与自动化',
    description:
      'Pytest + requests + Allure + YAML 数据驱动，结合 JSON Schema、PyMySQL 落库断言与 JMeter 基础压测，覆盖 Web、AI 与 SSE 场景。',
    tech: ['Pytest', 'Allure', 'JSON Schema', 'PyMySQL', 'JMeter', 'GitHub Actions'],
    repoPath: 'api-testing',
    accent: 'blue',
    stats: [
      { label: '自动化用例', value: '45' },
      { label: 'CI 任务', value: '4' },
    ],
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

export const showcaseProducts = [
  { id: 1, title: '校园代步自行车', category: '运动户外', condition: '九成新', price: 350, tone: 'green' },
  { id: 2, title: '宿舍书桌与台灯', category: '宿舍家具', condition: '成色良好', price: 85, tone: 'amber' },
  { id: 3, title: '考研资料与教材', category: '图书资料', condition: '九成新', price: 45, tone: 'blue' },
]

const showcaseConditionMap: Record<string, Condition> = {
  全新: 'NEW',
  九成新: 'LIKE_NEW',
  成色良好: 'GOOD',
  有使用痕迹: 'FAIR',
}

export const showcaseProductCards: ProductSummary[] = showcaseProducts.map((product) => ({
  id: product.id,
  title: product.title,
  price: product.price,
  originalPrice: null,
  condition: showcaseConditionMap[product.condition] ?? 'GOOD',
  coverImage: null,
  categoryId: 0,
  categoryName: product.category,
  status: 'ON_SALE',
  createdAt: '2026-12-01T10:00:00',
}))
