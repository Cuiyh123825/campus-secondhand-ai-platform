<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { ArrowRight, ExternalLink, Sparkles } from 'lucide-vue-next'
import ProductCard from '@/components/ProductCard.vue'
import ProjectCard from '@/components/ProjectCard.vue'
import ServiceStatus from '@/components/ServiceStatus.vue'
import SmartImage from '@/components/SmartImage.vue'
import StatePanel from '@/components/StatePanel.vue'
import { isShowcase, REPO_URL } from '@/config'
import {
  localRunSteps,
  projectCards,
  projectStats,
  showcaseProductCards,
} from '@/data/showcase'
import { marketApi } from '@/services/market'
import type { ProductSummary } from '@/types/api'

const router = useRouter()
const loading = ref(false)
const error = ref('')
const products = ref<ProductSummary[]>([])

const displayProducts = computed<ProductSummary[]>(() =>
  isShowcase ? showcaseProductCards : products.value,
)

function messageOf(value: unknown): string {
  return value instanceof Error ? value.message : '商品列表加载失败，请稍后重试'
}

async function loadProducts(): Promise<void> {
  if (isShowcase) {
    return
  }
  loading.value = true
  error.value = ''
  try {
    const page = await marketApi.listProducts({ page: 1, size: 4 })
    products.value = page.records
  } catch (caught) {
    error.value = messageOf(caught)
  } finally {
    loading.value = false
  }
}

async function goPublish(): Promise<void> {
  await router.push({ name: 'product-new' })
}

onMounted(loadProducts)
</script>

<template>
  <div class="home">
    <section class="home-hero">
      <div class="container home-hero__inner">
        <div class="home-hero__copy">
          <p class="eyebrow">{{ isShowcase ? 'FULL-STACK SHOWCASE' : 'CAMPUS FINDS · LOCAL DEMO' }}</p>

          <template v-if="isShowcase">
            <h1 class="home-hero__showcase-title">
              把三个项目，做成一册<br />
              <em>能翻、能玩、能验证</em><br />
              的作品集。
            </h1>
            <p class="home-hero__lead">
              从 Spring Boot 交易后端、FastAPI 轻量 AI，到可执行的接口测试框架。这里把一个全栈项目的架构、交互与验证证据放在同一页上。
            </p>
          </template>
          <template v-else>
            <h1>
              让闲置，遇见<br />
              <em>下一位同学。</em>
            </h1>
            <p class="home-hero__lead">
              校园里的二手交易，不必绕远路。发布一件闲置，收藏一份心动，或者让 AI 根据预算、成色和用途，帮你从真实在售商品里找一找。
            </p>
          </template>

          <div class="home-hero__actions">
            <template v-if="isShowcase">
              <RouterLink class="btn btn--primary btn--lg" to="/projects">
                浏览项目总览 <ArrowRight :size="17" />
              </RouterLink>
              <a class="btn btn--ghost btn--lg" :href="REPO_URL" target="_blank" rel="noreferrer">
                GitHub 源码 <ExternalLink :size="15" />
              </a>
            </template>
            <template v-else>
              <RouterLink class="btn btn--primary btn--lg" to="/market">
                逛逛闲置 <ArrowRight :size="17" />
              </RouterLink>
              <RouterLink class="btn btn--ghost btn--lg" to="/ai/guide">
                <Sparkles :size="16" /> 让 AI 帮我找
              </RouterLink>
            </template>
          </div>

          <div class="home-hero__meta">
            <ServiceStatus v-if="!isShowcase" />
            <div v-else class="home-hero__stats">
              <span><strong>{{ projectStats.total }}</strong> 项自动化测试</span>
              <span><strong>{{ projectStats.ciJobs }}</strong> 条 CI 任务</span>
              <span><strong>{{ projectStats.projects }}</strong> 个子项目</span>
            </div>
          </div>
          <p v-if="isShowcase" class="home-hero__demo-note">
            静态展示页 · 不连接后端 · 本地完整交互请按页面下方步骤运行
          </p>
        </div>

        <div class="home-hero__art" aria-hidden="true">
          <div class="hero-art">
            <div class="hero-art__back"></div>
            <div class="hero-art__card">
              <div class="hero-art__card-head">
                <span>今日上新</span>
                <span class="hero-art__pill">九成新</span>
              </div>
              <div class="hero-art__image">
                <SmartImage :src="null" alt="九成新公路自行车" seed="hero-bike" />
              </div>
              <div class="hero-art__card-body">
                <strong>九成新公路自行车</strong>
                <div>
                  <b>¥350</b>
                  <span>运动户外</span>
                </div>
              </div>
              <div class="hero-art__ai">
                <span class="hero-art__ai-label"><Sparkles :size="13" /> AI 导购</span>
                <p>“预算 500 以内，想要九成新，适合校园代步的车。”</p>
                <div class="hero-art__ai-bar"></div>
              </div>
            </div>
            <div class="hero-art__stamp">
              CAMPUS<br />
              FINDS
            </div>
            <div class="hero-art__note">{{ projectStats.projects }} projects · {{ projectStats.total }} automated checks · 1 codebase</div>
          </div>
        </div>
      </div>
    </section>

    <section class="section home-market">
      <div class="container">
        <div class="section-heading">
          <div>
            <p class="eyebrow">{{ isShowcase ? 'DEMO PREVIEW' : 'FRESH FINDS' }}</p>
            <h2>{{ isShowcase ? '路过一眼，看看在售什么。' : '刚刚上架，进来逛逛。' }}</h2>
            <p>
              {{
                isShowcase
                  ? '以下为演示数据，用于呈现商品卡片与交易闭环的页面气质。'
                  : '真实读取在售商品，支持分类、关键词和多种排序。'
              }}
            </p>
          </div>
          <div class="home-market__aside">
            <span v-if="isShowcase" class="chip">静态演示数据</span>
            <RouterLink v-else class="btn btn--ghost btn--sm" to="/market">
              查看全部 <ArrowRight :size="14" />
            </RouterLink>
          </div>
        </div>

        <div v-if="loading" class="home-market__grid" aria-label="正在加载商品">
          <div v-for="item in 4" :key="item" class="home-skeleton">
            <div class="home-skeleton__image"></div>
            <div class="home-skeleton__line"></div>
            <div class="home-skeleton__line home-skeleton__line--short"></div>
          </div>
        </div>

        <StatePanel
          v-else-if="error"
          tone="error"
          title="商品暂时没有加载出来"
          :description="error"
          action-label="重新加载"
          @action="loadProducts"
        />

        <StatePanel
          v-else-if="!displayProducts.length"
          title="还没有闲置上架"
          description="成为第一个发布的人，让一件物品在校园里继续流动。"
          action-label="发布闲置"
          @action="goPublish"
        />

        <div v-else class="home-market__grid">
          <ProductCard
            v-for="product in displayProducts"
            :key="product.id"
            :product="product"
            :interactive="!isShowcase"
          />
        </div>
      </div>
    </section>

    <section class="home-ai">
      <div class="container">
        <div class="home-ai__inner">
          <div class="home-ai__copy">
            <p class="eyebrow">AI, WITH GUARDRAILS</p>
            <h2>先找真实商品，<br /><em>再让 AI 开口。</em></h2>
            <p>
              不用向量库，也不用本地显卡。规则先提取预算、成色与用途，从数据库里找出在售商品，再把商品摘要和对话上下文交给模型。能推荐什么，由数据决定。
            </p>
            <div class="home-ai__chips">
              <span class="chip">规则提取</span>
              <span class="chip">MySQL 检索</span>
              <span class="chip">SSE 流式</span>
              <span class="chip">超时降级</span>
            </div>
          </div>

          <div class="home-ai__cards">
            <article class="home-ai__card">
              <div class="home-ai__card-head"><Sparkles :size="16" /> AI 导购</div>
              <p>“预算 500 以内，九成新，适合校园代步的自行车。”</p>
              <RouterLink v-if="!isShowcase" class="home-ai__link" to="/ai/guide">
                试试导购 <ArrowRight :size="14" />
              </RouterLink>
              <span v-else class="home-ai__static">静态预览</span>
            </article>
            <article class="home-ai__card home-ai__card--amber">
              <div class="home-ai__card-head"><Sparkles :size="16" /> 文案助手</div>
              <p>输入物品名称、成色和入手价，生成规范的标题、描述与参考价建议。</p>
              <RouterLink v-if="!isShowcase" class="home-ai__link" to="/ai/copywriting">
                开始写作 <ArrowRight :size="14" />
              </RouterLink>
              <span v-else class="home-ai__static">静态预览</span>
            </article>
          </div>
        </div>
      </div>
    </section>

    <section v-if="isShowcase" class="section home-projects">
      <div class="container">
        <div class="section-heading">
          <div>
            <p class="eyebrow">THREE PROJECTS</p>
            <h2>三个子项目，一条完整链路。</h2>
            <p>业务后端、AI 能力与质量保障分开建仓又彼此联动，统一在这个仓库里交付。</p>
          </div>
          <RouterLink class="btn btn--ghost btn--sm" to="/projects">
            展开项目总览 <ArrowRight :size="14" />
          </RouterLink>
        </div>
        <div class="home-projects__grid">
          <ProjectCard v-for="project in projectCards" :key="project.key" :project="project" />
        </div>
      </div>
    </section>

    <section v-else class="home-engineering">
      <div class="container">
        <div class="home-engineering__inner">
          <div>
            <p class="eyebrow">UNDER THE HOOD</p>
            <h2>看得见的功能，来自可验证的工程。</h2>
            <p>
              这个站点背后有三个子项目、{{ projectStats.total }} 项自动化测试和完整的技术文档。想继续往里看，可以从项目总览进入。
            </p>
          </div>
          <div class="home-engineering__stats">
            <div>
              <strong>{{ projectStats.projects }}</strong>
              <span>子项目</span>
            </div>
            <div>
              <strong>{{ projectStats.total }}</strong>
              <span>自动化测试</span>
            </div>
            <div>
              <strong>{{ projectStats.ciJobs }}</strong>
              <span>CI 任务</span>
            </div>
          </div>
          <div class="home-engineering__links">
            <RouterLink class="btn btn--primary btn--sm" to="/projects">
              项目总览 <ArrowRight :size="14" />
            </RouterLink>
            <a class="btn btn--ghost btn--sm" :href="REPO_URL" target="_blank" rel="noreferrer">
              GitHub <ExternalLink :size="13" />
            </a>
          </div>
        </div>
      </div>
    </section>

    <section v-if="isShowcase" class="section home-run">
      <div class="container">
        <div class="section-heading">
          <div>
            <p class="eyebrow">RUN IT LOCALLY</p>
            <h2>把作品，跑在你自己的机器上。</h2>
            <p>GitHub Pages 只承载静态展示层。完整的登录、发布、留言、AI 对话与测试，需要在本机启动三套服务。</p>
          </div>
        </div>

        <div class="home-run__grid">
          <ol class="home-run__steps">
            <li v-for="(step, index) in localRunSteps" :key="step.title">
              <span class="home-run__index">{{ String(index + 1).padStart(2, '0') }}</span>
              <div>
                <strong>{{ step.title }}</strong>
                <p>{{ step.detail }}</p>
              </div>
            </li>
          </ol>

          <aside class="home-run__aside">
            <p class="home-run__aside-label">QUICK START</p>
            <code>mvn spring-boot:run
uvicorn app.main:app --port 8000
npm run dev</code>
            <p>需要 JDK 17、Python 3.13、Node 22、MySQL 8 与 Redis。</p>
            <a class="btn btn--ghost btn--sm" :href="`${REPO_URL}#readme`" target="_blank" rel="noreferrer">
              查看 README <ExternalLink :size="13" />
            </a>
          </aside>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.home-hero {
  position: relative;
  overflow: hidden;
  padding: 58px 0 40px;
}

.home-hero::before {
  position: absolute;
  top: 8%;
  right: 4%;
  width: 420px;
  height: 420px;
  border: 1px solid rgba(38, 85, 65, 0.1);
  border-radius: 50%;
  content: '';
  pointer-events: none;
}

.home-hero__inner {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: 1.06fr 0.94fr;
  align-items: center;
  gap: 42px;
}

.home-hero h1 {
  max-width: 690px;
  margin: 16px 0 21px;
  color: var(--ink);
  font-family: var(--font-display);
  font-size: clamp(40px, 5.4vw, 72px);
  font-weight: 700;
  letter-spacing: -0.045em;
  line-height: 1.08;
}

.home-hero h1 em {
  color: var(--green);
  font-style: normal;
  background: linear-gradient(transparent 76%, rgba(200, 154, 78, 0.34) 76%);
}

.home-hero h1.home-hero__showcase-title {
  font-size: clamp(38px, 4.6vw, 58px);
  line-height: 1.14;
}

.home-hero__lead {
  max-width: 510px;
  margin: 0 0 25px;
  color: var(--ink-soft);
  font-size: 15px;
  line-height: 1.9;
}

.home-hero__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 11px;
}

.home-hero__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px;
  margin-top: 23px;
}

.home-hero__stats {
  display: flex;
  flex-wrap: wrap;
  gap: 19px;
  color: var(--ink-soft);
  font-size: 12px;
}

.home-hero__stats strong {
  margin-right: 3px;
  color: var(--ink);
  font-family: var(--font-display);
  font-size: 23px;
  font-weight: 700;
}

.home-hero__demo-note {
  margin: 11px 0 0;
  color: var(--ink-faint);
  font-size: 11px;
}

.home-hero__art {
  min-width: 0;
}

.hero-art {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 450px;
  padding: 24px 24px 54px;
}

.hero-art__back {
  position: absolute;
  top: 52px;
  left: 50%;
  width: min(335px, 82%);
  height: 330px;
  border: 1px solid rgba(38, 85, 65, 0.18);
  border-radius: 28px;
  background:
    linear-gradient(145deg, rgba(38, 85, 65, 0.14), transparent),
    #e7ecdf;
  transform: translateX(-50%) rotate(-5deg);
}

.hero-art__card {
  position: relative;
  z-index: 2;
  width: min(360px, 100%);
  padding: 15px;
  border: 1px solid var(--line);
  border-radius: 25px;
  background: var(--surface);
  box-shadow: var(--shadow-lg);
  transform: rotate(2.2deg);
}

.hero-art__card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1px 3px 10px;
  color: var(--ink-faint);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.05em;
}

.hero-art__pill {
  padding: 3px 8px;
  border-radius: 999px;
  color: #645018;
  background: var(--amber-soft);
  font-size: 10px;
}

.hero-art__image {
  height: 188px;
  overflow: hidden;
  border-radius: 17px;
}

.hero-art__card-body {
  padding: 13px 4px 3px;
}

.hero-art__card-body strong {
  display: block;
  margin-bottom: 10px;
  font-size: 17px;
  line-height: 1.35;
}

.hero-art__card-body div {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.hero-art__card-body b {
  color: var(--green);
  font-family: var(--font-display);
  font-size: 25px;
}

.hero-art__card-body span {
  color: var(--ink-faint);
  font-size: 11px;
}

.hero-art__ai {
  position: absolute;
  right: -30px;
  bottom: -27px;
  z-index: 3;
  width: 215px;
  padding: 13px;
  border-radius: 16px;
  color: #f6efe0;
  background: #24372c;
  box-shadow: 0 14px 25px rgba(31, 43, 36, 0.25);
  transform: rotate(-2deg);
}

.hero-art__ai-label {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #e5c78f;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.03em;
}

.hero-art__ai p {
  margin: 7px 0 11px;
  color: rgba(246, 239, 224, 0.8);
  font-size: 10px;
  line-height: 1.65;
}

.hero-art__ai-bar {
  width: 62%;
  height: 4px;
  border-radius: 999px;
  background: linear-gradient(90deg, #d8b171, rgba(216, 177, 113, 0.15));
}

.hero-art__stamp {
  position: absolute;
  top: 4px;
  right: 14px;
  z-index: 3;
  display: grid;
  place-items: center;
  width: 74px;
  height: 74px;
  border: 1px solid rgba(137, 99, 33, 0.45);
  border-radius: 50%;
  color: var(--amber-deep);
  font-family: var(--font-display);
  font-size: 10px;
  line-height: 1.15;
  letter-spacing: 0.15em;
  text-align: center;
  transform: rotate(9deg);
}

.hero-art__note {
  position: absolute;
  left: 34px;
  bottom: 5px;
  z-index: 4;
  padding: 6px 11px;
  border: 1px solid var(--line);
  border-radius: 999px;
  color: var(--ink-faint);
  background: var(--surface);
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 0.04em;
}

.home-market {
  padding-top: 35px;
}

.home-market__aside {
  display: flex;
  align-items: center;
}

.home-market__grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
}

.home-skeleton {
  overflow: hidden;
  padding-bottom: 18px;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.home-skeleton__image,
.home-skeleton__line {
  background: linear-gradient(90deg, #ede6d8 25%, #f8f4ea 50%, #ede6d8 75%);
  background-size: 200% 100%;
  animation: home-shimmer 1.4s ease-in-out infinite;
}

.home-skeleton__image {
  aspect-ratio: 4 / 3;
}

.home-skeleton__line {
  height: 11px;
  margin: 16px 17px 0;
  border-radius: 999px;
}

.home-skeleton__line--short {
  width: 48%;
  margin-top: 10px;
}

@keyframes home-shimmer {
  to {
    background-position: -200% 0;
  }
}

.home-ai {
  padding: 14px 0;
}

.home-ai__inner {
  display: grid;
  grid-template-columns: 1fr 1.08fr;
  gap: 40px;
  padding: 42px;
  border-radius: var(--radius-lg);
  color: #f4eedf;
  background:
    radial-gradient(circle at 93% 4%, rgba(200, 154, 78, 0.24), transparent 28%),
    linear-gradient(135deg, #213c30, #172a21);
  box-shadow: var(--shadow-lg);
}

.home-ai .eyebrow {
  color: #e4c38d;
}

.home-ai h2 {
  margin: 12px 0 16px;
  font-family: var(--font-display);
  font-size: clamp(29px, 3.4vw, 43px);
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.home-ai h2 em {
  color: #e4c38d;
  font-style: normal;
}

.home-ai__copy > p:not(.eyebrow) {
  max-width: 480px;
  margin: 0 0 21px;
  color: rgba(244, 238, 223, 0.66);
  font-size: 13px;
  line-height: 1.85;
}

.home-ai__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.home-ai__chips .chip {
  color: rgba(244, 238, 223, 0.8);
  background: rgba(255, 255, 255, 0.08);
}

.home-ai__cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.home-ai__card {
  display: flex;
  flex-direction: column;
  min-height: 172px;
  padding: 18px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 17px;
  background: rgba(255, 255, 255, 0.06);
}

.home-ai__card--amber {
  background: rgba(200, 154, 78, 0.13);
}

.home-ai__card-head {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #f6efe0;
  font-size: 13px;
  font-weight: 700;
}

.home-ai__card-head svg {
  color: #e4c38d;
}

.home-ai__card p {
  flex: 1;
  margin: 11px 0 15px;
  color: rgba(244, 238, 223, 0.6);
  font-size: 11px;
  line-height: 1.7;
}

.home-ai__link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  align-self: flex-start;
  color: #f1d39c;
  font-size: 11px;
  font-weight: 700;
  text-decoration: none;
}

.home-ai__link:hover {
  text-decoration: underline;
  text-underline-offset: 4px;
}

.home-ai__static {
  align-self: flex-start;
  color: rgba(244, 238, 223, 0.4);
  font-size: 10px;
  letter-spacing: 0.04em;
}

.home-projects__grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

.home-engineering {
  padding: 12px 0;
}

.home-engineering__inner {
  display: grid;
  grid-template-columns: 1.3fr auto auto;
  align-items: center;
  gap: 30px;
  padding: 27px 31px;
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  background: var(--surface);
}

.home-engineering h2 {
  margin: 8px 0 7px;
  font-family: var(--font-display);
  font-size: 29px;
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.home-engineering p:not(.eyebrow) {
  max-width: 570px;
  margin: 0;
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.75;
}

.home-engineering__stats {
  display: flex;
  gap: 24px;
}

.home-engineering__stats div {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.home-engineering__stats strong {
  color: var(--green);
  font-family: var(--font-display);
  font-size: 31px;
  line-height: 1.1;
}

.home-engineering__stats span {
  color: var(--ink-faint);
  font-size: 10px;
}

.home-engineering__links {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.home-run__grid {
  display: grid;
  grid-template-columns: 1.25fr 0.75fr;
  gap: 22px;
}

.home-run__steps {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.home-run__steps li {
  display: grid;
  grid-template-columns: 38px 1fr;
  gap: 13px;
  padding: 16px 18px;
  border: 1px solid var(--line);
  border-radius: 15px;
  background: var(--surface);
}

.home-run__index {
  color: var(--amber-deep);
  font-family: var(--font-display);
  font-size: 22px;
  line-height: 1.1;
}

.home-run__steps strong {
  display: block;
  margin-bottom: 3px;
  color: var(--ink);
  font-size: 13px;
}

.home-run__steps p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 11px;
  line-height: 1.7;
}

.home-run__aside {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  padding: 22px;
  border-radius: 20px;
  color: #f5efdf;
  background: #26392d;
}

.home-run__aside-label {
  margin: 0 0 13px;
  color: #e4c38d;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.15em;
}

.home-run__aside code {
  display: block;
  width: 100%;
  margin-bottom: 14px;
  padding: 12px;
  border-radius: 10px;
  color: #ebd6ae;
  background: rgba(0, 0, 0, 0.18);
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 10px;
  line-height: 1.8;
  white-space: pre-wrap;
}

.home-run__aside p:not(.home-run__aside-label) {
  margin: 0 0 16px;
  color: rgba(245, 239, 223, 0.6);
  font-size: 11px;
  line-height: 1.7;
}

.home-run__aside .btn {
  margin-top: auto;
  color: #f5efdf;
  border-color: rgba(245, 239, 223, 0.25);
}

.home-run__aside .btn:hover {
  background: rgba(255, 255, 255, 0.08);
}

@media (max-width: 1000px) {
  .home-hero__inner {
    grid-template-columns: 1fr;
  }

  .home-hero__copy {
    max-width: 720px;
  }

  .home-hero__art {
    max-width: 520px;
    margin: 0 auto;
  }

  .home-market__grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .home-ai__inner {
    grid-template-columns: 1fr;
    gap: 27px;
  }

  .home-projects__grid {
    grid-template-columns: 1fr;
  }

  .home-engineering__inner {
    grid-template-columns: 1fr auto;
  }

  .home-engineering__links {
    grid-column: 1 / -1;
  }

  .home-run__grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 700px) {
  .home-hero {
    padding-top: 38px;
  }

  .home-hero h1 {
    font-size: clamp(36px, 10.5vw, 54px);
  }

  .home-hero__art {
    padding: 10px 10px 54px;
    min-height: 400px;
  }

  .hero-art__card {
    width: min(325px, 100%);
  }

  .hero-art__ai {
    right: -7px;
    bottom: -33px;
    width: 192px;
  }

  .hero-art__stamp {
    top: 0;
    right: 0;
  }

  .hero-art__note {
    display: none;
  }

  .home-ai__inner {
    padding: 25px;
  }

  .home-ai__cards {
    grid-template-columns: 1fr;
  }

  .home-ai__card {
    min-height: auto;
  }

  .home-engineering__inner {
    grid-template-columns: 1fr;
    gap: 20px;
    padding: 23px;
  }

  .home-engineering__stats {
    gap: 28px;
  }

  .home-market__grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 480px) {
  .home-hero__actions {
    flex-direction: column;
    align-items: stretch;
  }

  .home-hero__actions .btn {
    width: 100%;
  }

  .home-hero__stats {
    gap: 12px;
  }

  .home-hero__stats strong {
    font-size: 20px;
  }

  .hero-art {
    min-height: 375px;
    padding-left: 4px;
    padding-right: 4px;
  }

  .hero-art__image {
    height: 165px;
  }

  .hero-art__ai {
    right: -1px;
    bottom: -31px;
    width: 180px;
  }

  .hero-art__back {
    top: 38px;
    height: 300px;
  }

  .home-engineering__stats strong {
    font-size: 27px;
  }
}
</style>
