<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import {
  Archive,
  ChevronLeft,
  ChevronRight,
  Plus,
  RotateCcw,
  Sparkles,
  Trash2,
} from 'lucide-vue-next'
import NegotiationPanel from '@/components/NegotiationPanel.vue'
import ProductCard from '@/components/ProductCard.vue'
import StatePanel from '@/components/StatePanel.vue'
import { useToastStore } from '@/stores/toast'
import { marketApi } from '@/services/market'
import type { ProductStatus, ProductSummary } from '@/types/api'
import { statusLabel } from '@/utils/format'

const router = useRouter()
const toast = useToastStore()

const PAGE_SIZE = 9
const products = ref<ProductSummary[]>([])
const page = ref(1)
const total = ref(0)
const loading = ref(false)
const error = ref('')
const statusFilter = ref<ProductStatus | ''>('')
const busyId = ref<number | null>(null)
const negotiationProduct = ref<ProductSummary | null>(null)

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / PAGE_SIZE)))
const emptyActionLabel = computed(() => (statusFilter.value ? '查看全部商品' : '发布第一件商品'))

function messageOf(value: unknown, fallback: string): string {
  return value instanceof Error ? value.message : fallback
}

async function load(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    const result = await marketApi.listMyProducts({
      page: page.value,
      size: PAGE_SIZE,
      status: statusFilter.value || undefined,
    })
    products.value = result.records
    total.value = result.total
    if (!result.records.length && page.value > 1 && result.total > 0) {
      page.value = 1
      await load()
    }
  } catch (caught) {
    products.value = []
    total.value = 0
    error.value = messageOf(caught, '我的商品暂时没有加载出来')
  } finally {
    loading.value = false
  }
}

async function changeFilter(status: ProductStatus | ''): Promise<void> {
  if (statusFilter.value === status) {
    return
  }
  statusFilter.value = status
  page.value = 1
  await load()
}

async function goPage(target: number): Promise<void> {
  if (target < 1 || target > totalPages.value || target === page.value) {
    return
  }
  page.value = target
  await load()
}

function isOrderLocked(product: ProductSummary): boolean {
  return product.status === 'RESERVED' || product.status === 'SOLD'
}

async function toggleStatus(product: ProductSummary): Promise<void> {
  if (busyId.value !== null || isOrderLocked(product)) {
    return
  }
  const next: ProductStatus = product.status === 'ON_SALE' ? 'OFF_SHELF' : 'ON_SALE'
  busyId.value = product.id
  try {
    await marketApi.changeProductStatus(product.id, next)
    toast.push(next === 'ON_SALE' ? '已重新上架' : '已下架', 'success')
    await load()
  } catch (caught) {
    toast.push(messageOf(caught, '状态修改失败'), 'error')
  } finally {
    busyId.value = null
  }
}

async function removeProduct(product: ProductSummary): Promise<void> {
  if (busyId.value !== null || isOrderLocked(product)) {
    return
  }
  if (!window.confirm(`确认删除「${product.title}」吗？删除后不可恢复。`)) {
    return
  }
  busyId.value = product.id
  try {
    await marketApi.deleteProduct(product.id)
    toast.push('商品已删除', 'success')
    await load()
  } catch (caught) {
    toast.push(messageOf(caught, '删除失败'), 'error')
  } finally {
    busyId.value = null
  }
}

async function handleEmptyAction(): Promise<void> {
  if (statusFilter.value) {
    await changeFilter('')
  } else {
    await router.push({ name: 'product-new' })
  }
}

onMounted(load)
</script>

<template>
  <div class="my-products">
    <div class="container">
      <div class="my-products__head">
        <div>
          <h1>我的商品</h1>
          <p>修改已发布商品的信息、上下架或删除。</p>
        </div>
        <RouterLink class="btn btn--primary" :to="{ name: 'product-new' }">
          <Plus :size="15" /> 发布商品
        </RouterLink>
      </div>

      <div class="my-products__toolbar">
        <div class="filter-tabs" role="tablist" aria-label="按状态筛选">
          <button
            type="button"
            class="filter-tab"
            :class="{ 'filter-tab--active': statusFilter === '' }"
            role="tab"
            :aria-selected="statusFilter === ''"
            @click="changeFilter('')"
          >
            全部
          </button>
          <button
            type="button"
            class="filter-tab"
            :class="{ 'filter-tab--active': statusFilter === 'ON_SALE' }"
            role="tab"
            :aria-selected="statusFilter === 'ON_SALE'"
            @click="changeFilter('ON_SALE')"
          >
            在售
          </button>
          <button
            type="button"
            class="filter-tab"
            :class="{ 'filter-tab--active': statusFilter === 'RESERVED' }"
            role="tab"
            :aria-selected="statusFilter === 'RESERVED'"
            @click="changeFilter('RESERVED')"
          >
            已预留
          </button>
          <button
            type="button"
            class="filter-tab"
            :class="{ 'filter-tab--active': statusFilter === 'SOLD' }"
            role="tab"
            :aria-selected="statusFilter === 'SOLD'"
            @click="changeFilter('SOLD')"
          >
            已售出
          </button>
          <button
            type="button"
            class="filter-tab"
            :class="{ 'filter-tab--active': statusFilter === 'OFF_SHELF' }"
            role="tab"
            :aria-selected="statusFilter === 'OFF_SHELF'"
            @click="changeFilter('OFF_SHELF')"
          >
            已下架
          </button>
        </div>
        <span class="my-products__count">共 {{ total }} 件</span>
      </div>

      <div v-if="loading" class="my-products__grid" aria-label="正在加载我的商品">
        <div v-for="item in 6" :key="item" class="my-products-skeleton">
          <div class="my-products-skeleton__image"></div>
          <div class="my-products-skeleton__line"></div>
          <div class="my-products-skeleton__line my-products-skeleton__line--short"></div>
        </div>
      </div>

      <StatePanel
        v-else-if="error"
        tone="error"
        title="我的商品暂时没有加载出来"
        :description="error"
        action-label="重新加载"
        @action="load"
      />

      <StatePanel
        v-else-if="!products.length"
        :title="statusFilter ? '这个状态下还没有商品' : '还没有发布过商品'"
        :description="statusFilter ? '切换到全部看看，或者重新上架一件。' : '发布第一件商品后，它会出现在这里。'"
        :action-label="emptyActionLabel"
        @action="handleEmptyAction"
      />

      <template v-else>
        <div class="my-products__grid">
          <ProductCard v-for="product in products" :key="product.id" :product="product">
            <div class="owner-actions">
              <template v-if="product.status === 'ON_SALE'">
                <RouterLink
                  class="owner-action"
                  :to="{ name: 'product-edit', params: { id: product.id } }"
                  title="编辑商品"
                >
                  编辑
                </RouterLink>
                <button
                  type="button"
                  class="owner-action owner-action--primary"
                  title="用 AI 分析买家出价"
                  @click="negotiationProduct = product"
                >
                  <Sparkles :size="12" /> 议价
                </button>
                <button
                  type="button"
                  class="owner-action"
                  :disabled="busyId !== null"
                  title="下架后不在商品列表公开展示"
                  @click="toggleStatus(product)"
                >
                  <Archive :size="12" /> 下架
                </button>
              </template>
              <button
                v-else-if="product.status === 'OFF_SHELF'"
                type="button"
                class="owner-action owner-action--primary"
                :disabled="busyId !== null"
                title="重新上架"
                @click="toggleStatus(product)"
              >
                <RotateCcw :size="12" /> 上架
              </button>
              <span
                v-else
                class="owner-action owner-action--locked"
                :title="product.status === 'RESERVED' ? '买家已申请购买，等待订单处理' : '商品已售出，不可再修改'"
              >
                {{ statusLabel(product.status) }}
              </span>
              <button
                v-if="!isOrderLocked(product)"
                type="button"
                class="owner-action owner-action--danger"
                :disabled="busyId !== null"
                title="删除商品"
                @click="removeProduct(product)"
              >
                <Trash2 :size="12" />
              </button>
            </div>
          </ProductCard>
        </div>

        <div v-if="totalPages > 1" class="my-products__pager" aria-label="分页">
          <button
            type="button"
            class="btn btn--ghost btn--sm"
            :disabled="page <= 1"
            @click="goPage(page - 1)"
          >
            <ChevronLeft :size="14" /> 上一页
          </button>
          <span>第 {{ page }} / {{ totalPages }} 页</span>
          <button
            type="button"
            class="btn btn--ghost btn--sm"
            :disabled="page >= totalPages"
            @click="goPage(page + 1)"
          >
            下一页 <ChevronRight :size="14" />
          </button>
        </div>
      </template>
    </div>

    <NegotiationPanel
      v-if="negotiationProduct"
      :product="negotiationProduct"
      @close="negotiationProduct = null"
    />
  </div>
</template>

<style scoped>
.my-products {
  padding: 46px 0 64px;
}

.my-products__head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 26px;
}

.my-products__head h1 {
  margin: 0 0 8px;
  font-size: clamp(30px, 4vw, 38px);
  font-weight: 600;
  line-height: 1.25;
  letter-spacing: -0.02em;
}

.my-products__head p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.8;
}

.my-products__toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 22px;
  padding-bottom: 2px;
  border-bottom: 1px solid var(--line);
}

.filter-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 22px;
}

.filter-tab {
  margin-bottom: -3px;
  padding: 0 0 10px;
  border: 0;
  border-bottom: 2px solid transparent;
  color: var(--ink-faint);
  background: transparent;
  font-size: 13px;
  cursor: pointer;
}

.filter-tab:hover {
  color: var(--ink);
}

.filter-tab--active {
  border-bottom-color: var(--accent);
  color: var(--ink);
  font-weight: 600;
}

.my-products__count {
  color: var(--ink-faint);
  font-size: 12px;
  white-space: nowrap;
}

.my-products__grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
}

.owner-actions {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.owner-action {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px 0;
  border: 0;
  color: var(--ink-soft);
  background: transparent;
  font-size: 12px;
  text-decoration: none;
  cursor: pointer;
}

.owner-action:hover:not(:disabled) {
  color: var(--accent);
}

.owner-action:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.owner-action--primary {
  color: var(--accent);
}

.owner-action--danger:hover:not(:disabled) {
  color: var(--danger);
}

.owner-action--locked {
  color: var(--ink-faint);
  cursor: default;
}

.my-products-skeleton {
  overflow: hidden;
  padding-bottom: 16px;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.my-products-skeleton__image,
.my-products-skeleton__line {
  background: var(--surface-muted);
  animation: my-products-pulse 1.2s ease-in-out infinite;
}

.my-products-skeleton__image {
  aspect-ratio: 4 / 3;
  border-bottom: 1px solid var(--line-soft);
}

.my-products-skeleton__line {
  height: 10px;
  margin: 14px 14px 0;
  border-radius: 2px;
}

.my-products-skeleton__line--short {
  width: 50%;
  margin-top: 8px;
}

@keyframes my-products-pulse {
  50% {
    opacity: 0.55;
  }
}

.my-products__pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  margin-top: 36px;
  color: var(--ink-faint);
  font-size: 13px;
}

@media (max-width: 960px) {
  .my-products__grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .my-products {
    padding-top: 34px;
  }

  .my-products__head {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }

  .my-products__head h1 {
    font-size: 30px;
  }

  .my-products__grid {
    grid-template-columns: 1fr;
  }

  .my-products__toolbar {
    align-items: flex-end;
  }

  .filter-tabs {
    gap: 16px;
  }

  .my-products__pager {
    justify-content: space-between;
    gap: 8px;
  }
}
</style>
