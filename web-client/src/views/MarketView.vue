<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ChevronLeft, ChevronRight, RotateCcw, Search } from 'lucide-vue-next'
import ProductCard from '@/components/ProductCard.vue'
import StatePanel from '@/components/StatePanel.vue'
import { marketApi } from '@/services/market'
import type { Category, ProductSummary } from '@/types/api'

const route = useRoute()
const router = useRouter()

const PAGE_SIZE = 12
const SORT_VALUES = ['latest', 'price_asc', 'price_desc']

const page = ref(1)
const total = ref(0)
const products = ref<ProductSummary[]>([])
const categories = ref<Category[]>([])
const loading = ref(false)
const error = ref('')
const categoryError = ref('')

const categoryParam = Number(route.query.categoryId)
const sortParam = typeof route.query.sort === 'string' && SORT_VALUES.includes(route.query.sort)
  ? route.query.sort
  : 'latest'

const filters = reactive({
  keyword: typeof route.query.keyword === 'string' ? route.query.keyword : '',
  categoryId: Number.isFinite(categoryParam) ? categoryParam : 0,
  sort: sortParam as string,
})

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / PAGE_SIZE)))
const hasFilters = computed(
  () => Boolean(filters.keyword.trim()) || filters.categoryId !== 0 || filters.sort !== 'latest',
)
const emptyActionLabel = computed(() => (hasFilters.value ? '清除筛选条件' : '发布闲置'))

function messageOf(value: unknown, fallback: string): string {
  return value instanceof Error ? value.message : fallback
}

async function loadCategories(): Promise<void> {
  categoryError.value = ''
  try {
    categories.value = await marketApi.getCategories()
  } catch (caught) {
    categoryError.value = messageOf(caught, '分类暂时没有加载出来')
  }
}

async function loadProducts(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    const result = await marketApi.listProducts({
      page: page.value,
      size: PAGE_SIZE,
      keyword: filters.keyword.trim() || undefined,
      categoryId: filters.categoryId || undefined,
      sort: filters.sort,
    })
    products.value = result.records
    total.value = result.total
  } catch (caught) {
    products.value = []
    total.value = 0
    error.value = messageOf(caught, '商品列表加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

async function applyFilters(): Promise<void> {
  page.value = 1
  await loadProducts()
}

async function resetFilters(): Promise<void> {
  filters.keyword = ''
  filters.categoryId = 0
  filters.sort = 'latest'
  await applyFilters()
}

async function goPage(target: number): Promise<void> {
  if (target < 1 || target > totalPages.value || target === page.value) {
    return
  }
  page.value = target
  await loadProducts()
}

async function handleEmptyAction(): Promise<void> {
  if (hasFilters.value) {
    await resetFilters()
  } else {
    await router.push({ name: 'product-new' })
  }
}

onMounted(() => {
  void Promise.all([loadCategories(), loadProducts()])
})
</script>

<template>
  <div class="market">
    <section class="market-head">
      <div class="container">
        <div class="market-head__title">
          <h1>商品</h1>
          <p>当前在售的校园闲置，支持分类筛选、关键词搜索和排序。</p>
        </div>
        <p class="market-count" aria-live="polite">
          <strong>{{ total }}</strong> 件在售
        </p>
      </div>
    </section>

    <section class="market-body">
      <div class="container">
        <form class="market-filter" @submit.prevent="applyFilters">
          <div class="market-filter__search">
            <Search :size="16" aria-hidden="true" />
            <label class="sr-only" for="market-keyword">搜索闲置</label>
            <input
              id="market-keyword"
              v-model="filters.keyword"
              class="input"
              type="search"
              placeholder="搜索教材、自行车、台灯"
              maxlength="60"
            />
          </div>

          <div class="market-filter__select">
            <label class="sr-only" for="market-category">按分类筛选</label>
            <select id="market-category" v-model.number="filters.categoryId" class="select" @change="applyFilters">
              <option :value="0">全部分类</option>
              <option v-for="category in categories" :key="category.id" :value="category.id">
                {{ category.name }}
              </option>
            </select>
          </div>

          <div class="market-filter__select">
            <label class="sr-only" for="market-sort">排序方式</label>
            <select id="market-sort" v-model="filters.sort" class="select" @change="applyFilters">
              <option value="latest">最新发布</option>
              <option value="price_asc">价格从低到高</option>
              <option value="price_desc">价格从高到低</option>
            </select>
          </div>

          <div class="market-filter__actions">
            <button type="submit" class="btn btn--primary">搜索</button>
            <button type="button" class="btn btn--ghost" @click="resetFilters">
              <RotateCcw :size="14" /> 重置
            </button>
          </div>
        </form>

        <p v-if="categoryError" class="notice notice--error market-category-error">
          分类加载失败：{{ categoryError }}。仍可按关键词浏览商品。
        </p>

        <div class="market-results">
          <div v-if="loading" class="market-grid" aria-label="正在加载商品">
            <div v-for="item in 8" :key="item" class="market-skeleton">
              <div class="market-skeleton__image"></div>
              <div class="market-skeleton__line"></div>
              <div class="market-skeleton__line market-skeleton__line--short"></div>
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
            title="没有找到符合条件的商品"
            description="换一个关键词、分类或排序方式，或者发布第一件闲置。"
            :action-label="emptyActionLabel"
            @action="handleEmptyAction"
          />

          <div v-else class="market-grid">
            <ProductCard v-for="product in products" :key="product.id" :product="product" />
          </div>
        </div>

        <div v-if="!loading && !error && totalPages > 1" class="market-pager" aria-label="分页">
          <button
            type="button"
            class="btn btn--ghost btn--sm"
            :disabled="page <= 1"
            aria-label="上一页"
            @click="goPage(page - 1)"
          >
            <ChevronLeft :size="15" /> 上一页
          </button>
          <span class="market-pager__label">第 {{ page }} / {{ totalPages }} 页</span>
          <button
            type="button"
            class="btn btn--ghost btn--sm"
            :disabled="page >= totalPages"
            aria-label="下一页"
            @click="goPage(page + 1)"
          >
            下一页 <ChevronRight :size="15" />
          </button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.market-head {
  padding: 54px 0 24px;
  border-bottom: 1px solid var(--line);
  background: var(--surface);
}

.market-head .container {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 28px;
}

.market-head h1 {
  margin: 0 0 8px;
  font-size: clamp(30px, 4vw, 38px);
  line-height: 1.25;
  letter-spacing: -0.02em;
}

.market-head__title p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.8;
}

.market-count {
  flex-shrink: 0;
  margin: 0 0 4px;
  color: var(--ink-faint);
  font-size: 13px;
}

.market-count strong {
  color: var(--ink);
  font-size: 22px;
  font-weight: 600;
}

.market-body {
  padding: 28px 0 64px;
}

.market-filter {
  display: grid;
  grid-template-columns: minmax(220px, 1fr) 160px 160px auto;
  gap: 10px;
  align-items: center;
  padding-bottom: 20px;
  border-bottom: 1px solid var(--line);
}

.market-filter__search {
  position: relative;
}

.market-filter__search > svg {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--ink-faint);
}

.market-filter__search .input {
  padding-left: 36px;
}

.market-filter__actions {
  display: flex;
  gap: 8px;
}

.market-category-error {
  margin-top: 16px;
}

.market-results {
  margin-top: 24px;
}

.market-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
  gap: 20px;
}

.market-skeleton {
  overflow: hidden;
  padding-bottom: 16px;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.market-skeleton__image,
.market-skeleton__line {
  background: var(--surface-muted);
  animation: market-pulse 1.2s ease-in-out infinite;
}

.market-skeleton__image {
  aspect-ratio: 4 / 3;
  border-bottom: 1px solid var(--line-soft);
}

.market-skeleton__line {
  height: 10px;
  margin: 14px 14px 0;
  border-radius: 2px;
}

.market-skeleton__line--short {
  width: 52%;
  margin-top: 8px;
}

@keyframes market-pulse {
  50% {
    opacity: 0.55;
  }
}

.market-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  margin-top: 38px;
}

.market-pager__label {
  color: var(--ink-faint);
  font-size: 13px;
}

@media (max-width: 900px) {
  .market-filter {
    grid-template-columns: minmax(0, 1fr) 150px 150px;
  }

  .market-filter__search {
    grid-column: 1 / -1;
  }

  .market-filter__actions {
    grid-column: 1 / -1;
  }
}

@media (max-width: 640px) {
  .market-head {
    padding: 40px 0 20px;
  }

  .market-head .container {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .market-count {
    margin: 0;
  }

  .market-filter {
    grid-template-columns: 1fr;
  }

  .market-filter__search,
  .market-filter__actions {
    grid-column: auto;
  }

  .market-filter__actions {
    flex-wrap: wrap;
  }

  .market-pager {
    justify-content: space-between;
    gap: 8px;
  }

  .market-pager__label {
    font-size: 12px;
  }
}
</style>
