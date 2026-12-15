<script setup lang="ts">
import {
  ArrowUpRight,
  Boxes,
  CheckCircle2,
  Code2,
  Database,
  ExternalLink,
  Github,
  Globe,
  Layers,
  Server,
  ShieldCheck,
  Sparkles,
  Workflow,
} from 'lucide-vue-next'
import { CI_URL, REPO_TREE_URL, REPO_URL } from '@/config'
import { projectCards, projectStats, localRunSteps } from '@/data/showcase'

const flows = [
  {
    index: '01',
    title: '发布与检索',
    detail: 'Vue 3 页面把商品信息交给 Spring Boot；MyBatis-Plus 写入 MySQL，Redis 缓存高频详情与列表。',
    tone: 'green',
    icon: Server,
  },
  {
    index: '02',
    title: 'AI 文案',
    detail: 'FastAPI 读取同类在售价格作为上下文，调用 DeepSeek 生成标题、描述和参考价区间。',
    tone: 'amber',
    icon: Sparkles,
  },
  {
    index: '03',
    title: 'AI 导购',
    detail: '先规则提取预算、成色和关键词，再从 MySQL 检索在售商品，最后通过 SSE 流式返回推荐。',
    tone: 'blue',
    icon: Sparkles,
  },
  {
    index: '04',
    title: '质量保障',
    detail: 'Pytest 覆盖接口、SSE、敏感词与落库断言；Allure 输出报告，JMeter 做本地冒烟压测。',
    tone: 'ink',
    icon: ShieldCheck,
  },
]

const repoTree = [
  { path: 'market-server/', detail: 'Spring Boot 后端：JWT、商品、收藏、留言树、DFA、缓存', icon: Server },
  { path: 'ai-assistant/', detail: 'FastAPI AI 服务：文案生成、规则导购、SSE、降级', icon: Sparkles },
  { path: 'api-testing/', detail: 'Pytest 自动化测试、Allure、JMeter 与测试数据', icon: ShieldCheck },
  { path: 'web-client/', detail: 'Vue 3 可视化前端与静态项目展示', icon: Globe },
  { path: 'deploy/', detail: 'SQL、环境变量模板、本地启停脚本', icon: Boxes },
  { path: 'docs/', detail: '架构、接口契约、部署与各阶段验收记录', icon: Code2 },
]
</script>

<template>
  <div class="projects-page">
    <section class="projects-hero">
      <div class="container projects-hero__inner">
        <div>
          <p class="eyebrow">THREE PROJECTS · ONE FLOW</p>
          <h1>把一件闲置的旅程，<br /><em>做成一套完整系统。</em></h1>
          <p class="projects-hero__lead">
            从校园二手交易后端，到轻量 AI 导购与文案，再到接口自动化与性能测试。三个项目各司其职，
            又通过同一套商品数据、同一组接口契约和同一个仓库连接起来。
          </p>
          <div class="projects-hero__actions">
            <a :href="REPO_URL" class="btn btn--primary" target="_blank" rel="noopener noreferrer">
              <Github :size="16" /> 查看 GitHub 仓库
            </a>
            <RouterLink :to="{ name: 'home' }" class="btn btn--ghost">
              <Globe :size="16" /> 回到首页
            </RouterLink>
          </div>
          <div class="projects-hero__stats">
            <span><strong>{{ projectStats.total }}</strong> 自动化测试</span>
            <span><strong>{{ projectStats.ciJobs }}</strong> 个 CI 任务</span>
            <span><strong>{{ projectStats.projects }}</strong> 个子项目</span>
          </div>
        </div>
        <div class="projects-hero__visual" aria-hidden="true">
          <div class="hero-visual__grid"></div>
          <div class="hero-visual__node hero-visual__node--web">
            <Globe :size="16" /><span>Vue 3</span><small>体验层</small>
          </div>
          <div class="hero-visual__node hero-visual__node--market">
            <Server :size="16" /><span>market-server</span><small>:8080</small>
          </div>
          <div class="hero-visual__node hero-visual__node--ai">
            <Sparkles :size="16" /><span>ai-assistant</span><small>:8000</small>
          </div>
          <div class="hero-visual__node hero-visual__node--data">
            <Database :size="16" /><span>MySQL + Redis</span><small>数据与上下文</small>
          </div>
          <div class="hero-visual__core">
            <span>3</span>
            <small>PROJECTS</small>
          </div>
        </div>
      </div>
    </section>

    <section class="projects-overview">
      <div class="container">
        <div class="section-heading">
          <div>
            <p class="eyebrow">PROJECT MAP</p>
            <h2>三个项目，各自解决一个问题</h2>
          </div>
          <p class="section-heading__note">每一层都保留可演示的边界，也都能单独讲清楚。</p>
        </div>
        <div class="project-grid">
          <article
            v-for="project in projectCards"
            :key="project.key"
            class="project-card card"
            :class="`project-card--${project.accent}`"
          >
            <div class="project-card__top">
              <span class="project-card__index">{{ project.index }}</span>
              <span class="project-card__tagline">{{ project.tagline }}</span>
            </div>
            <h3>{{ project.name }}</h3>
            <p>{{ project.description }}</p>
            <div class="project-card__tech">
              <span v-for="item in project.tech" :key="item">{{ item }}</span>
            </div>
            <div class="project-card__stats">
              <div v-for="stat in project.stats" :key="stat.label">
                <strong>{{ stat.value }}</strong>
                <span>{{ stat.label }}</span>
              </div>
            </div>
            <a
              :href="`${REPO_TREE_URL}/${project.repoPath}`"
              class="project-card__link"
              target="_blank"
              rel="noopener noreferrer"
            >
              查看 {{ project.repoPath }}/ 目录 <ArrowUpRight :size="14" />
            </a>
          </article>
        </div>
      </div>
    </section>

    <section class="projects-arch-section">
      <div class="container">
        <div class="section-heading">
          <div>
            <p class="eyebrow">SYSTEM MAP</p>
            <h2>一张图看懂它们怎么连在一起</h2>
          </div>
          <p class="section-heading__note">前端是入口，两个服务是能力，MySQL 是事实来源，测试与 CI 是质量护栏。</p>
        </div>

        <div class="arch-board card">
          <div class="arch-layer">
            <div class="arch-layer__head">
              <span>01</span>
              <div>
                <strong>体验层</strong>
                <small>浏览器 / Vue 3</small>
              </div>
            </div>
            <div class="arch-box arch-box--wide arch-box--green">
              <Globe :size="19" />
              <div>
                <strong>可视化前端 · web-client</strong>
                <span>市集 · 发布 · 收藏 · 留言 · AI 文案 · AI 导购 · 项目总览</span>
              </div>
            </div>
          </div>

          <div class="arch-connector" aria-hidden="true"><span></span></div>

          <div class="arch-layer">
            <div class="arch-layer__head">
              <span>02</span>
              <div>
                <strong>业务服务层</strong>
                <small>两台可独立启动的服务</small>
              </div>
            </div>
            <div class="arch-box-row">
              <div class="arch-box arch-box--green">
                <Server :size="19" />
                <div>
                  <strong>market-server</strong>
                  <span>Spring Boot 3 · :8080</span>
                  <small>JWT / 商品 / 收藏 / 留言树 / DFA / 缓存</small>
                </div>
              </div>
              <div class="arch-box arch-box--amber">
                <Sparkles :size="19" />
                <div>
                  <strong>ai-assistant</strong>
                  <span>FastAPI · :8000</span>
                  <small>规则导购 / DeepSeek / SSE / 降级</small>
                </div>
              </div>
            </div>
          </div>

          <div class="arch-connector" aria-hidden="true"><span></span></div>

          <div class="arch-layer">
            <div class="arch-layer__head">
              <span>03</span>
              <div>
                <strong>数据与模型层</strong>
                <small>商品事实、缓存上下文与模型能力</small>
              </div>
            </div>
            <div class="arch-box-row arch-box-row--three">
              <div class="arch-box arch-box--ink">
                <Database :size="19" />
                <div>
                  <strong>MySQL 8</strong>
                  <span>校园二手业务库</span>
                  <small>商品 / 分类 / 收藏 / 留言 / 敏感词</small>
                </div>
              </div>
              <div class="arch-box arch-box--ink">
                <Layers :size="19" />
                <div>
                  <strong>Redis</strong>
                  <span>缓存与对话上下文</span>
                  <small>商品详情 / 列表版本 / 会话短期记忆</small>
                </div>
              </div>
              <div class="arch-box arch-box--amber">
                <Sparkles :size="19" />
                <div>
                  <strong>DeepSeek API</strong>
                  <span>文案与导购模型</span>
                  <small>只接收数据库里的商品摘要作为事实上下文</small>
                </div>
              </div>
            </div>
          </div>

          <div class="arch-quality">
            <div class="arch-quality__head">
              <Workflow :size="17" />
              <div>
                <strong>质量护栏</strong>
                <small>独立于业务链路，但每次提交都会运行</small>
              </div>
            </div>
            <div class="arch-quality__items">
              <span><CheckCircle2 :size="13" /> market-server · 42 tests</span>
              <span><CheckCircle2 :size="13" /> ai-assistant · 41 tests</span>
              <span><CheckCircle2 :size="13" /> api-testing · 45 tests</span>
              <span><Github :size="13" /> GitHub Actions · 3 jobs</span>
            </div>
            <div class="arch-quality__flow">
              <span>Pytest / Allure / JMeter</span>
              <span>→</span>
              <span>接口 / SSE / 敏感词 / 落库断言</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="projects-flow-section">
      <div class="container">
        <div class="section-heading">
          <div>
            <p class="eyebrow">DATA IN MOTION</p>
            <h2>一条闲置，在系统里走四步</h2>
          </div>
          <p class="section-heading__note">不画概念大饼，只把每一次请求的去向写清楚。</p>
        </div>
        <div class="flow-grid">
          <article v-for="flow in flows" :key="flow.index" class="flow-card" :class="`flow-card--${flow.tone}`">
            <div class="flow-card__head">
              <span>{{ flow.index }}</span>
              <component :is="flow.icon" :size="18" />
            </div>
            <h3>{{ flow.title }}</h3>
            <p>{{ flow.detail }}</p>
          </article>
        </div>
      </div>
    </section>

    <section class="projects-repo-section">
      <div class="container projects-repo-layout">
        <div>
          <div class="section-heading">
            <div>
              <p class="eyebrow">REPOSITORY</p>
              <h2>一个仓库，按职责分区</h2>
            </div>
          </div>
          <div class="repo-list">
            <div v-for="item in repoTree" :key="item.path" class="repo-item">
              <component :is="item.icon" :size="17" />
              <div>
                <code>{{ item.path }}</code>
                <p>{{ item.detail }}</p>
              </div>
            </div>
          </div>
        </div>

        <aside class="run-card card">
          <div class="run-card__head">
            <p class="eyebrow">RUN LOCALLY</p>
            <h2>本地跑起来</h2>
          </div>
          <ol class="run-steps">
            <li v-for="step in localRunSteps" :key="step.title">
              <strong>{{ step.title }}</strong>
              <span>{{ step.detail }}</span>
            </li>
          </ol>
          <div class="run-card__commands">
            <code>cd market-server &amp;&amp; mvn spring-boot:run</code>
            <code>cd ai-assistant</code>
            <code>cd web-client &amp;&amp; npm run dev</code>
          </div>
          <p class="run-card__note">
            GitHub Pages 展示的是静态版本，实时商品和 AI 对话请在本地启动服务后体验。
          </p>
          <div class="run-card__links">
            <a :href="REPO_URL" target="_blank" rel="noopener noreferrer">
              <ExternalLink :size="13" /> 仓库首页
            </a>
            <a :href="CI_URL" target="_blank" rel="noopener noreferrer">
              <ExternalLink :size="13" /> CI 运行记录
            </a>
          </div>
        </aside>
      </div>
    </section>

    <section class="projects-closing">
      <div class="container projects-closing__inner">
        <div>
          <p class="eyebrow">WHY IT WORKS</p>
          <h2>一个可控的范围，<br />比十个宏大概念更接近真实交付。</h2>
        </div>
        <div class="projects-closing__points">
          <p><CheckCircle2 :size="15" /> JWT、分页、缓存、DFA、留言树，全部落在可调用的接口上。</p>
          <p><CheckCircle2 :size="15" /> AI 只做检索增强与文案辅助，不引入向量库，也不假装无所不能。</p>
          <p><CheckCircle2 :size="15" /> 测试覆盖接口、异常与落库，CI 每次提交都会给出结果。</p>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.projects-page {
  padding-bottom: 0;
}

.projects-hero {
  padding: 68px 0 56px;
}

.projects-hero__inner {
  display: grid;
  grid-template-columns: minmax(0, 1.03fr) minmax(0, 0.97fr);
  align-items: center;
  gap: 58px;
}

.projects-hero h1 {
  margin: 15px 0 19px;
  font-family: var(--font-display);
  font-size: clamp(38px, 4.6vw, 58px);
  line-height: 1.14;
  letter-spacing: -0.045em;
}

.projects-hero h1 em {
  color: var(--green);
  font-style: normal;
  background: linear-gradient(transparent 76%, rgba(200, 154, 78, 0.34) 76%);
}

.projects-hero__lead {
  max-width: 580px;
  margin: 0 0 25px;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.9;
}

.projects-hero__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 28px;
}

.projects-hero__stats {
  display: flex;
  flex-wrap: wrap;
  gap: 22px;
  padding-top: 21px;
  border-top: 1px solid var(--line);
  color: var(--ink-faint);
  font-size: 11px;
}

.projects-hero__stats strong {
  margin-right: 4px;
  color: var(--ink);
  font-family: var(--font-display);
  font-size: 25px;
}

.projects-hero__visual {
  position: relative;
  height: 360px;
}

.hero-visual__grid {
  position: absolute;
  inset: 10px 0 0 10px;
  border: 1px solid var(--line);
  border-radius: 29px;
  background-image: linear-gradient(var(--line-soft) 1px, transparent 1px),
    linear-gradient(90deg, var(--line-soft) 1px, transparent 1px);
  background-size: 34px 34px;
  transform: rotate(3deg);
}

.hero-visual__core {
  position: absolute;
  top: 50%;
  left: 50%;
  z-index: 1;
  display: grid;
  place-items: center;
  width: 107px;
  height: 107px;
  border: 1px solid rgba(200, 154, 78, 0.5);
  border-radius: 50%;
  background: var(--amber-bg);
  box-shadow: var(--shadow-md);
  transform: translate(-50%, -50%);
}

.hero-visual__core span {
  color: var(--amber-deep);
  font-family: var(--font-display);
  font-size: 46px;
  line-height: 1;
}

.hero-visual__core small {
  color: var(--amber-deep);
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.16em;
}

.hero-visual__node {
  position: absolute;
  z-index: 2;
  display: grid;
  grid-template-columns: auto 1fr;
  align-items: center;
  gap: 1px 7px;
  width: 164px;
  border: 1px solid var(--line);
  border-radius: 13px;
  padding: 11px 12px;
  background: var(--surface);
  box-shadow: var(--shadow-md);
}

.hero-visual__node svg {
  grid-row: 1 / span 2;
  color: var(--green);
}

.hero-visual__node span {
  font-size: 11px;
  font-weight: 700;
}

.hero-visual__node small {
  color: var(--ink-faint);
  font-size: 9px;
}

.hero-visual__node--web {
  top: 10px;
  left: 8px;
  transform: rotate(-4deg);
}

.hero-visual__node--market {
  top: 32px;
  right: 1px;
  transform: rotate(4deg);
}

.hero-visual__node--ai {
  bottom: 25px;
  left: 14px;
  transform: rotate(3deg);
}

.hero-visual__node--data {
  right: 7px;
  bottom: 0;
  transform: rotate(-3deg);
}

.projects-overview,
.projects-arch-section,
.projects-flow-section,
.projects-repo-section {
  padding: 55px 0;
}

.projects-overview,
.projects-flow-section {
  background: rgba(255, 253, 248, 0.58);
  border-top: 1px solid var(--line-soft);
  border-bottom: 1px solid var(--line-soft);
}

.section-heading__note {
  max-width: 390px;
  margin: 0;
  color: var(--ink-faint);
  font-size: 12px;
  line-height: 1.7;
  text-align: right;
}

.project-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 17px;
}

.project-card {
  position: relative;
  display: flex;
  flex-direction: column;
  padding: 23px;
  overflow: hidden;
}

.project-card::before {
  content: '';
  position: absolute;
  top: 0;
  right: 21px;
  left: 21px;
  height: 3px;
  border-radius: 0 0 4px 4px;
  background: var(--green);
}

.project-card--amber::before {
  background: var(--amber);
}

.project-card--blue::before {
  background: var(--blue);
}

.project-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.project-card__index {
  color: var(--ink-faint);
  font-family: var(--font-display);
  font-size: 28px;
}

.project-card__tagline {
  color: var(--green);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

.project-card--amber .project-card__tagline {
  color: var(--amber-deep);
}

.project-card--blue .project-card__tagline {
  color: var(--blue);
}

.project-card h3 {
  min-height: 52px;
  margin: 11px 0 9px;
  font-family: var(--font-display);
  font-size: 24px;
  line-height: 1.32;
}

.project-card > p {
  flex: 1;
  margin: 0 0 15px;
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.8;
}

.project-card__tech {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-bottom: 19px;
}

.project-card__tech span {
  border: 1px solid var(--line-soft);
  border-radius: 5px;
  padding: 4px 6px;
  color: var(--ink-faint);
  background: #fbf9f4;
  font-size: 9px;
}

.project-card__stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 19px;
}

.project-card__stats div {
  border-radius: 9px;
  padding: 9px 10px;
  background: #fbf9f4;
}

.project-card__stats strong {
  display: block;
  color: var(--ink);
  font-family: var(--font-display);
  font-size: 20px;
}

.project-card__stats span {
  display: block;
  margin-top: 2px;
  color: var(--ink-faint);
  font-size: 9px;
}

.project-card__link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--green);
  font-size: 11px;
  font-weight: 700;
  text-decoration: none;
}

.project-card__link:hover {
  text-decoration: underline;
  text-underline-offset: 3px;
}

.arch-board {
  padding: 25px;
}

.arch-layer {
  display: flex;
  align-items: center;
  gap: 25px;
  padding: 9px 0;
}

.arch-layer__head {
  flex: none;
  display: flex;
  align-items: flex-start;
  gap: 11px;
  width: 160px;
}

.arch-layer__head > span {
  color: var(--amber-deep);
  font-family: var(--font-display);
  font-size: 19px;
}

.arch-layer__head strong {
  display: block;
  margin-top: 3px;
  font-size: 12px;
}

.arch-layer__head small {
  display: block;
  margin-top: 3px;
  color: var(--ink-faint);
  font-size: 10px;
  line-height: 1.5;
}

.arch-box-row {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 11px;
}

.arch-box-row--three {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.arch-box {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  border: 1px solid var(--line-soft);
  border-radius: 12px;
  padding: 13px;
  background: #fbf9f4;
}

.arch-box > svg {
  flex: none;
  margin-top: 1px;
  color: var(--green);
}

.arch-box strong {
  display: block;
  font-size: 12px;
}

.arch-box span {
  display: block;
  margin-top: 3px;
  color: var(--ink-soft);
  font-size: 10px;
}

.arch-box small {
  display: block;
  margin-top: 4px;
  color: var(--ink-faint);
  font-size: 9px;
  line-height: 1.5;
}

.arch-box--wide {
  flex: 1;
}

.arch-box--wide > svg {
  color: var(--green);
}

.arch-box--amber {
  background: var(--amber-bg);
}

.arch-box--amber > svg {
  color: var(--amber-deep);
}

.arch-box--ink {
  background: #f2efe8;
}

.arch-box--ink > svg {
  color: var(--ink-soft);
}

.arch-connector {
  display: flex;
  justify-content: center;
  padding-left: 185px;
}

.arch-connector span {
  display: block;
  width: 1px;
  height: 22px;
  background: linear-gradient(var(--line), var(--amber));
  position: relative;
}

.arch-connector span::after {
  content: '';
  position: absolute;
  bottom: -1px;
  left: -3px;
  width: 7px;
  height: 7px;
  border-right: 1px solid var(--amber);
  border-bottom: 1px solid var(--amber);
  transform: rotate(45deg);
}

.arch-quality {
  display: grid;
  grid-template-columns: 0.9fr 1.1fr;
  gap: 16px 24px;
  margin-top: 25px;
  padding: 19px;
  border: 1px dashed var(--line);
  border-radius: 14px;
  background: rgba(255, 253, 248, 0.72);
}

.arch-quality__head {
  display: flex;
  align-items: flex-start;
  gap: 9px;
}

.arch-quality__head svg {
  flex: none;
  margin-top: 2px;
  color: var(--green);
}

.arch-quality__head strong {
  display: block;
  font-size: 12px;
}

.arch-quality__head small {
  display: block;
  margin-top: 4px;
  color: var(--ink-faint);
  font-size: 10px;
  line-height: 1.5;
}

.arch-quality__items {
  display: flex;
  flex-wrap: wrap;
  align-content: flex-start;
  gap: 7px;
}

.arch-quality__items span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  border-radius: 6px;
  padding: 6px 8px;
  color: var(--ink-soft);
  background: #fff;
  font-size: 10px;
}

.arch-quality__items svg {
  color: var(--green);
}

.arch-quality__flow {
  grid-column: 1 / -1;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding-top: 12px;
  border-top: 1px solid var(--line-soft);
  color: var(--ink-faint);
  font-size: 10px;
}

.arch-quality__flow span:nth-child(2) {
  color: var(--amber-deep);
}

.flow-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 13px;
}

.flow-card {
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 18px;
  background: var(--surface);
}

.flow-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--green);
}

.flow-card__head > span {
  color: var(--ink-faint);
  font-family: var(--font-display);
  font-size: 25px;
}

.flow-card--amber .flow-card__head {
  color: var(--amber-deep);
}

.flow-card--blue .flow-card__head {
  color: var(--blue);
}

.flow-card--ink .flow-card__head {
  color: var(--ink-soft);
}

.flow-card h3 {
  margin: 12px 0 7px;
  font-size: 14px;
}

.flow-card p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 11px;
  line-height: 1.75;
}

.projects-repo-layout {
  display: grid;
  grid-template-columns: 1fr 0.78fr;
  align-items: start;
  gap: 40px;
}

.repo-list {
  display: grid;
  gap: 1px;
  margin-top: 18px;
}

.repo-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 14px 0;
  border-bottom: 1px solid var(--line-soft);
}

.repo-item > svg {
  flex: none;
  margin-top: 2px;
  color: var(--green);
}

.repo-item code {
  color: var(--ink);
  font-family: 'Cascadia Code', 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  font-weight: 700;
}

.repo-item p {
  margin: 5px 0 0;
  color: var(--ink-soft);
  font-size: 11px;
  line-height: 1.65;
}

.run-card {
  padding: 24px;
  background: var(--green);
  border-color: transparent;
  color: #f8f5ed;
}

.run-card .eyebrow {
  color: #d9b879;
}

.run-card h2 {
  margin: 8px 0 17px;
  font-family: var(--font-display);
  font-size: 29px;
}

.run-steps {
  display: grid;
  gap: 12px;
  margin: 0 0 18px;
  padding: 0 0 0 17px;
  font-size: 11px;
  line-height: 1.65;
}

.run-steps li::marker {
  color: #d9b879;
  font-family: var(--font-display);
}

.run-steps strong {
  display: block;
  margin-bottom: 2px;
  color: #fff;
}

.run-steps span {
  color: rgba(248, 245, 237, 0.72);
}

.run-card__commands {
  display: grid;
  gap: 5px;
  padding: 12px;
  border-radius: 9px;
  background: rgba(0, 0, 0, 0.17);
}

.run-card__commands code {
  color: #ecdbbe;
  font-size: 10px;
  line-height: 1.5;
}

.run-card__note {
  margin: 14px 0;
  color: rgba(248, 245, 237, 0.68);
  font-size: 10px;
  line-height: 1.7;
}

.run-card__links {
  display: flex;
  flex-wrap: wrap;
  gap: 13px;
}

.run-card__links a {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #fff;
  font-size: 10px;
  font-weight: 700;
  text-decoration: none;
}

.run-card__links a:hover {
  text-decoration: underline;
  text-underline-offset: 3px;
}

.projects-closing {
  padding: 54px 0;
  background: var(--ink);
  color: #f7f2e7;
}

.projects-closing__inner {
  display: grid;
  grid-template-columns: 0.95fr 1.05fr;
  align-items: center;
  gap: 44px;
}

.projects-closing .eyebrow {
  color: #d9b879;
}

.projects-closing h2 {
  margin: 11px 0 0;
  font-family: var(--font-display);
  font-size: clamp(28px, 3.3vw, 42px);
  line-height: 1.25;
}

.projects-closing__points {
  display: grid;
  gap: 11px;
}

.projects-closing__points p {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  margin: 0;
  color: rgba(247, 242, 231, 0.73);
  font-size: 12px;
  line-height: 1.75;
}

.projects-closing__points svg {
  flex: none;
  margin-top: 3px;
  color: #d9b879;
}

@media (max-width: 1050px) {
  .projects-hero__inner,
  .projects-repo-layout {
    grid-template-columns: 1fr;
  }

  .projects-hero__visual {
    display: none;
  }

  .project-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .flow-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .projects-closing__inner {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .projects-hero {
    padding-top: 46px;
  }

  .arch-layer {
    align-items: flex-start;
    flex-direction: column;
    gap: 10px;
  }

  .arch-layer__head {
    width: auto;
  }

  .arch-box-row,
  .arch-box-row--three,
  .arch-quality {
    width: 100%;
    grid-template-columns: 1fr;
  }

  .arch-connector {
    justify-content: flex-start;
    padding-left: 10px;
  }

  .arch-quality__flow {
    grid-column: auto;
  }
}

@media (max-width: 580px) {
  .project-grid,
  .flow-grid {
    grid-template-columns: 1fr;
  }

  .section-heading {
    align-items: flex-start;
    flex-direction: column;
  }

  .section-heading__note {
    text-align: left;
  }

  .arch-board {
    padding: 17px;
  }

  .run-card {
    padding: 20px;
  }
}
</style>
