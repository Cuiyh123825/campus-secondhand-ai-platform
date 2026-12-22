<script setup lang="ts">
import { ArrowUpRight, ExternalLink } from 'lucide-vue-next'
import { RouterLink } from 'vue-router'
import ProjectCard from '@/components/ProjectCard.vue'
import { CI_URL, REPO_TREE_URL, REPO_URL } from '@/config'
import { localRunSteps, projectCards, projectStats } from '@/data/showcase'

const flows = [
  {
    index: '01',
    title: '发布与检索',
    detail: 'Vue 3 页面把商品信息交给 Spring Boot；MyBatis-Plus 读写 MySQL，Redis 缓存高频详情与列表。',
  },
  {
    index: '02',
    title: '文案生成',
    detail: 'FastAPI 读取同类在售价格作为上下文，调用 DeepSeek 生成商品标题、描述和参考价区间。',
  },
  {
    index: '03',
    title: '按需求找货',
    detail: '服务端提取预算、成色和关键词，从 MySQL 检索在售商品，再通过 SSE 流式返回模型总结。',
  },
  {
    index: '04',
    title: '质量验证',
    detail: 'Pytest 覆盖接口、SSE、敏感词与落库断言，Allure 输出报告，JMeter 计划用于本地冒烟压测。',
  },
]

const systemRows = [
  { role: '浏览器 · Vue 3', detail: '商品、发布、收藏、留言、订单、通知、评价、议价、找货与文案页面', meta: '本地 5173' },
  { role: 'market-server', detail: 'JWT、商品、收藏、留言树、订单、通知、评价/信用、DFA 与缓存', meta: 'Spring Boot · 8080' },
  { role: 'ai-assistant', detail: '文案生成、规则找货、价格建议、卖家议价、SSE 与超时降级', meta: 'FastAPI · 8000' },
  { role: 'MySQL 8', detail: '商品、分类、收藏、留言、订单、通知和敏感词的事实来源', meta: '3306' },
  { role: 'Redis', detail: '商品缓存、列表版本号、对话上下文与限流', meta: '6379' },
  { role: 'GitHub Actions', detail: '5 个 CI 任务与静态展示站发布', meta: '提交后自动运行' },
]

const repoTree = [
  { path: 'market-server/', detail: 'Spring Boot 后端：JWT、商品、收藏、留言树、订单、通知、DFA、缓存' },
  { path: 'ai-assistant/', detail: 'FastAPI 文案生成、规则找货、价格建议、SSE 与降级' },
  { path: 'api-testing/', detail: 'Pytest 接口测试、Allure、JMeter 与测试数据' },
  { path: 'web-client/', detail: 'Vue 3 前端与静态展示站' },
  { path: 'deploy/', detail: 'SQL、环境变量模板、本地启停脚本' },
  { path: 'docs/', detail: '架构、接口契约、部署与各阶段验收记录' },
]

const boundaries = [
  'JWT、分页、缓存、DFA、留言树、订单与通知都落在可调用接口上，范围清楚，方便演示。',
  '文案、找货与定价只做检索/规则增强，不引入向量库；价格由后端确定性计算，模型失败时保留模板解释。',
  '交易只支持线下面交和状态记录，不接在线支付；接口、异常与落库均有测试，CI 在每次提交时运行。',
]
</script>

<template>
  <div class="projects">
    <section class="page-intro">
      <div class="container page-intro__grid">
        <div>
          <h1>三个项目，一套完整流程</h1>
          <p class="page-intro__lead">
            从校园二手交易后端，到 AI 文案与找货，再到接口自动化测试和可视化前端。四个部分共用同一套商品数据、接口契约和仓库。
          </p>
          <div class="page-intro__actions">
            <a :href="REPO_URL" class="btn btn--primary" target="_blank" rel="noopener noreferrer">
              查看 GitHub 仓库 <ExternalLink :size="14" />
            </a>
            <RouterLink :to="{ name: 'home' }" class="btn btn--ghost">回到首页</RouterLink>
          </div>
          <dl class="facts">
            <div>
              <dt>项目</dt>
              <dd>{{ projectStats.projects }}</dd>
            </div>
            <div>
              <dt>自动化测试</dt>
              <dd>{{ projectStats.total }}</dd>
            </div>
            <div>
              <dt>CI 任务</dt>
              <dd>{{ projectStats.ciJobs }}</dd>
            </div>
          </dl>
        </div>

        <aside class="entry-list" aria-label="项目入口">
          <p class="aside-label">项目入口</p>
          <a v-for="project in projectCards" :key="project.key" :href="`${REPO_TREE_URL}/${project.repoPath}`" target="_blank" rel="noopener noreferrer">
            <span>{{ project.repoPath }}/</span>
            <ArrowUpRight :size="14" />
          </a>
          <a :href="`${REPO_URL}#readme`" target="_blank" rel="noopener noreferrer">
            <span>README</span>
            <ArrowUpRight :size="14" />
          </a>
        </aside>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-heading">
          <div>
            <h2>项目说明</h2>
            <p>每个项目都保留可单独运行、单独说明的边界。</p>
          </div>
        </div>
        <div class="project-list">
          <ProjectCard v-for="project in projectCards" :key="project.key" :project="project" />
        </div>
      </div>
    </section>

    <section class="section section--surface">
      <div class="container">
        <div class="section-heading">
          <div>
            <h2>系统组成</h2>
            <p>前端是入口，两个服务是能力，MySQL 是事实来源，测试与 CI 是质量检查。</p>
          </div>
        </div>
        <div class="system-table">
          <div v-for="row in systemRows" :key="row.role" class="system-row">
            <strong>{{ row.role }}</strong>
            <span>{{ row.detail }}</span>
            <small>{{ row.meta }}</small>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-heading">
          <div>
            <h2>一次请求的去向</h2>
            <p>以一次商品浏览、文案生成、找货或测试为例。</p>
          </div>
        </div>
        <div class="flow-list">
          <article v-for="flow in flows" :key="flow.index" class="flow-item">
            <span>{{ flow.index }}</span>
            <h3>{{ flow.title }}</h3>
            <p>{{ flow.detail }}</p>
          </article>
        </div>
      </div>
    </section>

    <section class="section section--surface">
      <div class="container repo-layout">
        <div>
          <div class="section-heading">
            <div>
              <h2>仓库结构</h2>
              <p>一个仓库，按职责分区。</p>
            </div>
          </div>
          <div class="repo-list">
            <div v-for="item in repoTree" :key="item.path" class="repo-row">
              <a :href="`${REPO_TREE_URL}/${item.path}`" target="_blank" rel="noopener noreferrer">
                <code>{{ item.path }}</code>
                <ArrowUpRight :size="14" />
              </a>
              <p>{{ item.detail }}</p>
            </div>
          </div>
        </div>

        <aside class="run-panel">
          <p class="aside-label">本地运行</p>
          <ol class="run-list">
            <li v-for="step in localRunSteps" :key="step.title">
              <strong>{{ step.title }}</strong>
              <span>{{ step.detail }}</span>
            </li>
          </ol>
          <pre class="run-code"><code>deploy/local/start-local.ps1
deploy/local/run-market-server.ps1 -Environment demo
deploy/local/run-ai-assistant.ps1 -Environment demo
cd web-client
npm run dev</code></pre>
          <p class="run-note">GitHub Pages 展示的是静态版本，实时商品和完整交互请在本地启动服务后体验。</p>
          <div class="run-links">
            <a :href="REPO_URL" target="_blank" rel="noopener noreferrer">仓库首页 <ExternalLink :size="13" /></a>
            <a :href="CI_URL" target="_blank" rel="noopener noreferrer">CI 运行记录 <ExternalLink :size="13" /></a>
          </div>
        </aside>
      </div>
    </section>

    <section class="section">
      <div class="container closing">
        <div>
          <h2>范围与边界</h2>
          <p>三个项目各自解决一个问题，边界比概念数量更重要。</p>
        </div>
        <div class="closing-list">
          <p v-for="item in boundaries" :key="item">{{ item }}</p>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.page-intro {
  padding: 64px 0 56px;
  border-bottom: 1px solid var(--line);
  background: var(--surface);
}

.page-intro__grid {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(0, 0.8fr);
  gap: 56px;
  align-items: start;
}

.page-intro h1 {
  margin: 0 0 16px;
  font-size: clamp(32px, 4vw, 42px);
  line-height: 1.25;
  letter-spacing: -0.02em;
}

.page-intro__lead {
  max-width: 640px;
  margin: 0;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.8;
}

.page-intro__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 28px;
}

.facts {
  display: flex;
  gap: 40px;
  margin: 32px 0 0;
  padding-top: 18px;
  border-top: 1px solid var(--line);
}

.facts div {
  display: flex;
  flex-direction: column-reverse;
  gap: 4px;
}

.facts dt {
  color: var(--ink-faint);
  font-size: 12px;
}

.facts dd {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}

.aside-label {
  margin: 0 0 12px;
  color: var(--ink-faint);
  font-size: 12px;
}

.entry-list {
  padding-top: 4px;
  border-top: 1px solid var(--ink);
}

.entry-list a {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 13px 0;
  border-bottom: 1px solid var(--line);
  color: var(--ink);
  font-size: 14px;
  text-decoration: none;
}

.entry-list a:hover {
  color: var(--accent);
}

.entry-list svg {
  flex-shrink: 0;
  color: var(--ink-faint);
}

.project-list {
  border-bottom: 1px solid var(--line);
}

.section--surface {
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  background: var(--surface);
}

.system-table {
  border-top: 1px solid var(--ink);
}

.system-row {
  display: grid;
  grid-template-columns: 220px minmax(0, 1fr) 170px;
  gap: 24px;
  align-items: baseline;
  padding: 14px 0;
  border-bottom: 1px solid var(--line);
}

.system-row strong {
  font-size: 14px;
  font-weight: 600;
}

.system-row span {
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.7;
}

.system-row small {
  color: var(--ink-faint);
  font-size: 12px;
  text-align: right;
}

.flow-list {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 28px;
}

.flow-item {
  padding-top: 14px;
  border-top: 1px solid var(--ink);
}

.flow-item > span {
  color: var(--ink-faint);
  font-family: var(--font-mono);
  font-size: 12px;
}

.flow-item h3 {
  margin: 12px 0 8px;
  font-size: 16px;
  font-weight: 600;
}

.flow-item p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.8;
}

.repo-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
  gap: 64px;
  align-items: start;
}

.repo-list {
  border-top: 1px solid var(--ink);
}

.repo-row {
  padding: 13px 0;
  border-bottom: 1px solid var(--line);
}

.repo-row a {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--ink);
  text-decoration: none;
}

.repo-row a:hover {
  color: var(--accent);
}

.repo-row code {
  font-family: var(--font-mono);
  font-size: 13px;
}

.repo-row svg {
  color: var(--ink-faint);
}

.repo-row p {
  margin: 5px 0 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.65;
}

.run-panel {
  padding-top: 2px;
  border-top: 1px solid var(--ink);
}

.run-list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.run-list li {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 11px 0;
  border-bottom: 1px solid var(--line);
}

.run-list strong {
  font-size: 13px;
  font-weight: 600;
}

.run-list span {
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.7;
}

.run-code {
  margin: 18px 0 0;
  padding: 13px;
  overflow-x: auto;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  color: var(--ink-soft);
  background: var(--bg);
  font-size: 12px;
  line-height: 1.8;
}

.run-note {
  margin: 14px 0 0;
  color: var(--ink-faint);
  font-size: 12px;
  line-height: 1.7;
}

.run-links {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-top: 14px;
}

.run-links a {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--ink);
  font-size: 13px;
  font-weight: 500;
  text-decoration: none;
}

.run-links a:hover {
  color: var(--accent);
  text-decoration: underline;
}

.closing {
  display: grid;
  grid-template-columns: minmax(0, 0.8fr) minmax(0, 1.2fr);
  gap: 56px;
  align-items: start;
}

.closing h2 {
  margin: 0 0 10px;
  font-size: 24px;
  font-weight: 600;
}

.closing > div > p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.8;
}

.closing-list {
  border-top: 1px solid var(--ink);
}

.closing-list p {
  margin: 0;
  padding: 14px 0;
  border-bottom: 1px solid var(--line);
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.8;
}

@media (max-width: 960px) {
  .page-intro__grid,
  .repo-layout,
  .closing {
    grid-template-columns: 1fr;
    gap: 32px;
  }

  .flow-list {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .system-row {
    grid-template-columns: 180px minmax(0, 1fr);
  }

  .system-row small {
    grid-column: 2;
    text-align: left;
  }
}

@media (max-width: 640px) {
  .page-intro {
    padding: 40px 0;
  }

  .page-intro h1 {
    font-size: 30px;
  }

  .page-intro__lead {
    font-size: 15px;
  }

  .facts {
    gap: 28px;
  }

  .facts dd {
    font-size: 18px;
  }

  .flow-list {
    grid-template-columns: 1fr;
    gap: 22px;
  }

  .system-row {
    grid-template-columns: 1fr;
    gap: 5px;
  }

  .system-row small {
    grid-column: auto;
  }

  .page-intro__actions {
    flex-direction: column;
    align-items: stretch;
  }

  .page-intro__actions .btn {
    width: 100%;
  }
}
</style>
