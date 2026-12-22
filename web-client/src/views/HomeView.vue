<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { ArrowRight, ArrowUpRight, ExternalLink } from 'lucide-vue-next'
import ProductCard from '@/components/ProductCard.vue'
import ProjectCard from '@/components/ProjectCard.vue'
import ServiceStatus from '@/components/ServiceStatus.vue'
import StatePanel from '@/components/StatePanel.vue'
import { isShowcase, REPO_URL } from '@/config'
import { localRunSteps, projectCards, projectStats } from '@/data/showcase'
import { marketApi } from '@/services/market'
import type { ProductSummary } from '@/types/api'
import marketShot from '@/assets/screenshots/market.png'
import detailShot from '@/assets/screenshots/product-detail.png'
import guideShot from '@/assets/screenshots/ai-guide.png'
import copyShot from '@/assets/screenshots/ai-copywriting.png'
import orderShot from '@/assets/screenshots/order-detail.png'
import notificationsShot from '@/assets/screenshots/notifications.png'
import adminShot from '@/assets/screenshots/admin.png'

const router = useRouter()
const loading = ref(false)
const error = ref('')
const products = ref<ProductSummary[]>([])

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
      <div class="container home-hero__inner" :class="{ 'home-hero__inner--showcase': isShowcase }">
        <div class="home-hero__copy">
          <template v-if="isShowcase">
            <h1>校园二手交易平台</h1>
            <p class="home-hero__lead">
              包含商品发布与检索、收藏留言、JWT 与敏感词过滤的交易后端，基于 DeepSeek 的找货与文案服务，以及接口自动化测试框架。
            </p>
            <div class="home-hero__actions">
              <RouterLink class="btn btn--primary btn--lg" to="/projects">
                查看项目说明 <ArrowRight :size="16" />
              </RouterLink>
              <a class="btn btn--ghost btn--lg" :href="REPO_URL" target="_blank" rel="noreferrer">
                GitHub 仓库 <ExternalLink :size="14" />
              </a>
            </div>
            <div class="home-hero__meta">
              <span>{{ projectStats.projects }} 个项目</span>
              <span>{{ projectStats.total }} 项测试</span>
              <span>{{ projectStats.ciJobs }} 个 CI 任务</span>
              <span>Spring Boot / FastAPI / Vue 3</span>
            </div>
            <p class="home-hero__note">GitHub Pages 是静态展示页，完整交互需要在本地运行。</p>
          </template>

          <template v-else>
            <h1>校园二手交易</h1>
            <p class="home-hero__lead">
              发布和查找校园闲置，收藏感兴趣的商品并留言咨询。也可以根据预算和成色找货，或生成商品标题、描述和参考价。
            </p>
            <div class="home-hero__actions">
              <RouterLink class="btn btn--primary btn--lg" to="/market">
                浏览商品 <ArrowRight :size="16" />
              </RouterLink>
              <RouterLink class="btn btn--ghost btn--lg" to="/products/new">
                发布闲置
              </RouterLink>
            </div>
            <div class="home-hero__meta">
              <ServiceStatus />
            </div>
          </template>
        </div>

        <figure v-if="isShowcase" class="hero-shot">
          <div class="hero-shot__frame">
            <img :src="marketShot" alt="本地运行时的商品列表页面" />
          </div>
          <figcaption>本地模式：商品列表</figcaption>
        </figure>

        <div v-else class="home-tools">
          <p class="home-tools__label">工具</p>
          <RouterLink class="tool-link" to="/ai/guide">
            <span class="tool-link__copy">
              <strong>按需求找货</strong>
              <small>按预算、成色和用途检索在售商品</small>
            </span>
            <ArrowUpRight :size="16" />
          </RouterLink>
          <RouterLink class="tool-link" to="/ai/copywriting">
            <span class="tool-link__copy">
              <strong>生成商品文案</strong>
              <small>生成标题、描述和参考价区间</small>
            </span>
            <ArrowUpRight :size="16" />
          </RouterLink>
        </div>
      </div>
    </section>

    <section v-if="isShowcase" class="section home-projects">
      <div class="container">
        <div class="section-heading">
          <div>
            <h2>项目组成</h2>
            <p>一个仓库内的交易后端、AI 服务、接口测试和可视化前端。</p>
          </div>
        </div>
        <div class="project-list">
          <ProjectCard v-for="project in projectCards" :key="project.key" :project="project" />
        </div>
      </div>
    </section>

    <section v-if="isShowcase" class="section home-shots">
      <div class="container">
        <div class="section-heading">
          <div>
            <h2>界面</h2>
            <p>本地运行后的真实页面截图，覆盖商品、AI 导购、订单与运营治理。本地未配置模型密钥时，AI 页面会明确提示降级兜底。</p>
          </div>
        </div>

        <figure class="shot shot--wide">
          <div class="shot__frame">
            <img :src="marketShot" alt="商品列表页面" loading="lazy" />
          </div>
          <figcaption>商品列表：分类、关键词检索和排序</figcaption>
        </figure>

        <div class="shot-row">
          <figure class="shot">
            <div class="shot__frame">
              <img :src="detailShot" alt="商品详情和留言页面" loading="lazy" />
            </div>
            <figcaption>商品详情与留言</figcaption>
          </figure>
          <figure class="shot">
            <div class="shot__frame">
              <img :src="guideShot" alt="按需求找货页面" loading="lazy" />
            </div>
            <figcaption>按需求找货</figcaption>
          </figure>
          <figure class="shot">
            <div class="shot__frame">
              <img :src="copyShot" alt="商品文案生成页面" loading="lazy" />
            </div>
            <figcaption>商品文案</figcaption>
          </figure>
        </div>

        <div class="shot-row">
          <figure class="shot">
            <div class="shot__frame">
              <img :src="orderShot" alt="订单详情、订单沟通与评价页面" loading="lazy" />
            </div>
            <figcaption>订单详情：状态、沟通和评价</figcaption>
          </figure>
          <figure class="shot">
            <div class="shot__frame">
              <img :src="notificationsShot" alt="订单通知中心页面" loading="lazy" />
            </div>
            <figcaption>通知中心</figcaption>
          </figure>
          <figure class="shot">
            <div class="shot__frame">
              <img :src="adminShot" alt="管理员举报处置工作台页面" loading="lazy" />
            </div>
            <figcaption>管理员工作台</figcaption>
          </figure>
        </div>
      </div>
    </section>

    <section v-if="isShowcase" class="section home-run">
      <div class="container">
        <div class="section-heading">
          <div>
            <h2>本地运行</h2>
            <p>GitHub Pages 只展示静态页面；登录、发布、留言、找货和文案需要启动本地服务。</p>
          </div>
        </div>

        <div class="run-grid">
          <ol class="run-steps">
            <li v-for="(step, index) in localRunSteps" :key="step.title">
              <span class="run-step__index">{{ index + 1 }}</span>
              <div>
                <strong>{{ step.title }}</strong>
                <p>{{ step.detail }}</p>
              </div>
            </li>
          </ol>

          <aside class="run-aside">
            <p class="run-aside__label">启动命令</p>
            <pre class="run-code"><code>deploy/local/start-local.ps1
deploy/local/run-market-server.ps1 -Environment demo
deploy/local/run-ai-assistant.ps1 -Environment demo
cd web-client
npm run dev</code></pre>
            <p class="run-aside__note">需要 JDK 17、Python 3.13、Node 22、MySQL 8 和 Redis。</p>
            <a class="run-aside__link" :href="`${REPO_URL}#readme`" target="_blank" rel="noreferrer">
              查看 README <ExternalLink :size="13" />
            </a>
          </aside>
        </div>
      </div>
    </section>

    <section v-else class="section home-market">
      <div class="container">
        <div class="section-heading">
          <div>
            <h2>最新在售</h2>
            <p>当前在售商品，按发布时间排序。</p>
          </div>
          <RouterLink class="btn btn--ghost btn--sm" to="/market">
            查看全部 <ArrowRight :size="14" />
          </RouterLink>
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
          v-else-if="!products.length"
          title="还没有闲置上架"
          description="发布第一件闲置，它会出现在这里。"
          action-label="发布闲置"
          @action="goPublish"
        />

        <div v-else class="home-market__grid">
          <ProductCard v-for="product in products" :key="product.id" :product="product" />
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.home-hero {
  padding: 72px 0 64px;
  border-bottom: 1px solid var(--line);
  background: var(--surface);
}

.home-hero__inner {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
  align-items: center;
  gap: 64px;
}

.home-hero__inner--showcase {
  grid-template-columns: minmax(0, 0.95fr) minmax(0, 1.05fr);
}

.home-hero h1 {
  margin: 0 0 18px;
  font-size: clamp(40px, 5vw, 56px);
  font-weight: 600;
  line-height: 1.15;
  letter-spacing: -0.02em;
}

.home-hero__lead {
  max-width: 540px;
  margin: 0;
  color: var(--ink-soft);
  font-size: 16px;
  line-height: 1.8;
}

.home-hero__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 28px;
}

.home-hero__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 20px;
  margin-top: 28px;
  color: var(--ink-faint);
  font-size: 13px;
}

.home-hero__note {
  margin: 12px 0 0;
  color: var(--ink-faint);
  font-size: 12px;
}

.hero-shot {
  min-width: 0;
  margin: 0;
}

.hero-shot__frame {
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface-muted);
  box-shadow: var(--shadow-frame);
}

.hero-shot__frame img {
  display: block;
  width: 100%;
  aspect-ratio: 16 / 10;
  object-fit: cover;
  object-position: top;
}

.hero-shot figcaption {
  margin-top: 10px;
  color: var(--ink-faint);
  font-size: 12px;
}

.home-tools {
  border-top: 1px solid var(--line);
}

.home-tools__label {
  margin: 0;
  padding: 12px 0;
  color: var(--ink-faint);
  font-size: 12px;
}

.tool-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 18px 0;
  border-top: 1px solid var(--line);
  color: var(--ink);
  text-decoration: none;
}

.tool-link:last-child {
  border-bottom: 1px solid var(--line);
}

.tool-link:hover {
  color: var(--accent);
}

.tool-link__copy {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.tool-link strong {
  font-size: 16px;
  font-weight: 600;
}

.tool-link small {
  color: var(--ink-soft);
  font-size: 13px;
}

.tool-link svg {
  flex-shrink: 0;
  color: var(--ink-faint);
}

.home-projects {
  padding-bottom: 32px;
}

.project-list {
  border-bottom: 0;
}

.home-shots {
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  background: var(--surface);
}

.shot {
  margin: 0;
}

.shot__frame {
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface-muted);
}

.shot__frame img {
  display: block;
  width: 100%;
  height: 100%;
  aspect-ratio: 4 / 3;
  object-fit: cover;
  object-position: top;
}

.shot--wide .shot__frame {
  box-shadow: var(--shadow-frame);
}

.shot--wide .shot__frame img {
  aspect-ratio: 16 / 9;
}

.shot figcaption {
  margin-top: 9px;
  color: var(--ink-faint);
  font-size: 12px;
}

.shot-row {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
  margin-top: 20px;
}

.home-run {
  background: var(--bg);
}

.run-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
  gap: 56px;
  align-items: start;
}

.run-steps {
  margin: 0;
  padding: 0;
  list-style: none;
}

.run-steps li {
  display: grid;
  grid-template-columns: 26px minmax(0, 1fr);
  gap: 14px;
  padding: 17px 0;
  border-top: 1px solid var(--line);
}

.run-steps li:last-child {
  border-bottom: 1px solid var(--line);
}

.run-step__index {
  padding-top: 2px;
  color: var(--accent);
  font-family: var(--font-mono);
  font-size: 12px;
}

.run-steps strong {
  display: block;
  margin-bottom: 3px;
  font-size: 15px;
  font-weight: 600;
}

.run-steps p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.7;
}

.run-aside {
  padding-top: 17px;
  border-top: 1px solid var(--line);
}

.run-aside__label {
  margin: 0 0 10px;
  color: var(--ink-faint);
  font-size: 12px;
}

.run-code {
  margin: 0;
  padding: 14px;
  overflow-x: auto;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  color: var(--ink-soft);
  background: var(--surface);
  font-size: 12px;
  line-height: 1.8;
}

.run-aside__note {
  margin: 14px 0 0;
  color: var(--ink-faint);
  font-size: 12px;
  line-height: 1.65;
}

.run-aside__link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 14px;
  color: var(--ink);
  font-size: 13px;
  font-weight: 500;
  text-decoration: none;
}

.run-aside__link:hover {
  color: var(--accent);
  text-decoration: underline;
}

.home-market {
  padding-top: 64px;
}

.home-market__grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 18px;
}

.home-skeleton {
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  overflow: hidden;
  padding-bottom: 16px;
  background: var(--surface);
}

.home-skeleton__image,
.home-skeleton__line {
  background: var(--surface-muted);
  animation: home-pulse 1.2s ease-in-out infinite;
}

.home-skeleton__image {
  aspect-ratio: 4 / 3;
  border-bottom: 1px solid var(--line-soft);
}

.home-skeleton__line {
  height: 10px;
  margin: 14px 14px 0;
  border-radius: 2px;
}

.home-skeleton__line--short {
  width: 48%;
  margin-top: 8px;
}

@keyframes home-pulse {
  50% {
    opacity: 0.55;
  }
}

@media (max-width: 1000px) {
  .home-hero__inner,
  .home-hero__inner--showcase {
    grid-template-columns: 1fr;
    gap: 36px;
  }

  .hero-shot {
    max-width: 700px;
  }

  .home-tools {
    max-width: 600px;
  }

  .home-market__grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .shot-row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .run-grid {
    grid-template-columns: 1fr;
    gap: 32px;
  }
}

@media (max-width: 640px) {
  .home-hero {
    padding: 44px 0 40px;
  }

  .home-hero h1 {
    font-size: 36px;
  }

  .home-hero__lead {
    font-size: 15px;
  }

  .home-market__grid {
    grid-template-columns: 1fr;
  }

  .shot-row {
    grid-template-columns: 1fr;
  }

  .home-hero__actions {
    flex-direction: column;
    align-items: stretch;
  }

  .home-hero__actions .btn {
    width: 100%;
  }
}
</style>
