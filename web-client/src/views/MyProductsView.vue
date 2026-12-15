<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import {
  Archive,
  ChevronLeft,
  ChevronRight,
  Plus,
  RotateCcw,
  Trash2,
} from 'lucide-vue-next'
import ProductCard from '@/components/ProductCard.vue'
import StatePanel from '@/components/StatePanel.vue'
import { useToastStore } from '@/stores/toast'
import { marketApi } from '@/services/market'
import type { ProductStatus, ProductSummary } from '@/types/api'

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

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / PAGE_SIZE)))
const emptyActionLabel = computed(() => (statusFilter.value ? '查看全部闲置' : '发布第一件闲置'))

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
    error.value = messageOf(caught, '我的闲置暂时没有加载出来')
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

async function toggleStatus(product: ProductSummary): Promise<void> {
  if (busyId.value !== null) {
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
  if (busyId.value !== null) {
    return
  }
  if (!window.confirm(`确认删除「${product.title}」吗？删除后不可恢复。`)) {
    return
  }
  busyId.value = product.id
  try {
    await marketApi.deleteProduct(product.id)
    toast.push('闲置已删除', 'success')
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
  <div class="my-products-page">
    <div class="container">
      <div class="my-products-head">
        <div>
          <p class="eyebrow">YOUR SHELF</p>
          <h1>我的闲置</h1>
          <p>上架、下架、修改信息或删除。每一件闲置都从这里开始流转。</p>
        </div>
        <RouterLink class="btn btn--primary btn--lg" :to="{ name: 'product-new' }">
          <Plus :size="17" /> 发布闲置
        </RouterLink>
      </div>

      <div class="my-products-toolbar">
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
            :class="{ 'filter-tab--active': statusFilter === 'OFF_SHELF' }"
            role="tab"
            :aria-selected="statusFilter === 'OFF_SHELF'"
            @click="changeFilter('OFF_SHELF')"
          >
            已下架
          </button>
        </div>
        <span class="my-products-toolbar__count">共 {{ total }} 件</span>
      </div>

      <div v-if="loading" class="my-products-grid" aria-label="正在加载我的闲置">
        <div v-for="item in 6" :key="item" class="my-products-skeleton">
          <div class="my-products-skeleton__image"></div>
          <div class="my-products-skeleton__line"></div>
          <div class="my-products-skeleton__line my-products-skeleton__line--short"></div>
        </div>
      </div>

      <StatePanel
        v-else-if="error"
        tone="error"
        title="我的闲置暂时没有加载出来"
        :description="error"
        action-label="重新加载"
        @action="load"
      />

      <StatePanel
        v-else-if="!products.length"
        :title="statusFilter ? '这个状态下还没有闲置' : '还没有发布过闲置'"
        :description="statusFilter ? '切换到全部看看，或者重新上架一件。' : '把暂时用不上的东西写下来，让它遇到需要的人。'"
        :action-label="emptyActionLabel"
        @action="handleEmptyAction"
      />

      <template v-else>
        <div class="my-products-grid">
          <ProductCard v-for="product in products" :key="product.id" :product="product">
            <div class="owner-actions">
              <template v-if="product.status === 'ON_SALE'">
                <RouterLink
                  class="owner-action"
                  :to="{ name: 'product-edit', params: { id: product.id } }"
                  title="编辑这件闲置"
                >
                  编辑
                </RouterLink>
                <button
                  type="button"
                  class="owner-action"
                  :disabled="busyId !== null"
                  title="下架后不在市集公开展示"
                  @click="toggleStatus(product)"
                >
                  <Archive :size="13" /> 下架
                </button>
              </template>
              <button
                v-else
                type="button"
                class="owner-action owner-action--primary"
                :disabled="busyId !== null"
                title="重新上架"
                @click="toggleStatus(product)"
              >
                <RotateCcw :size="13" /> 上架
              </button>
              <button
                type="button"
                class="owner-action owner-action--danger"
                :disabled="busyId !== null"
                title="删除这件闲置"
                @click="removeProduct(product)"
              >
                <Trash2 :size="13" />
              </button>
            </div>
          </ProductCard>
        </div>

        <div v-if="totalPages > 1" class="my-products-pager" aria-label="分页">
          <button
            type="button"
            class="btn btn--ghost btn--sm"
            :disabled="page <= 1"
            @click="goPage(page - 1)"
          >
            <ChevronLeft :size="15" /> 上一页
          </button>
          <span>第 {{ page }} / {{ totalPages }} 页</span>
          <button
            type="button"
            class="btn btn--ghost btn--sm"
            :disabled="page >= totalPages"
            @click="goPage(page + 1)"
          >
            下一页 <ChevronRight :size="15" />
          </button>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.my-products-page {
  padding: 46px 0 55px;
}

.my-products-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 23px;
  margin-bottom: 28px;
}

.my-products-head h1 {
  margin: 11px 0 9px;
  font-family: var(--font-display);
  font-size: clamp(37px, 4.5vw, 55px);
  letter-spacing: -0.04em;
  line-height: 1.1;
}

.my-products-head p:not(.eyebrow) {
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.8;
}

.my-products-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 15px;
  margin-bottom: 20px;
  padding-bottom: 13px;
  border-bottom: 1px solid var(--line);
}

.filter-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.filter-tab {
  padding: 7px 13px;
  border: 1px solid transparent;
  border-radius: 999px;
  color: var(--ink-soft);
  background: transparent;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}

.filter-tab:hover {
  color: var(--green);
}

.filter-tab--active {
  color: var(--green-deep);
  background: var(--green-soft);
}

.my-products-toolbar__count {
  color: var(--ink-faint);
  font-size: 11px;
  white-space: nowrap;
}

.my-products-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 19px;
}

.my-products-skeleton {
  overflow: hidden;
  padding-bottom: 18px;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.my-products-skeleton__image,
.my-products-skeleton__line {
  background: linear-gradient(90deg, #ede6d8 25%, #f8f4ea 50%, #ede6d8 75%);
  background-size: 200% 100%;
  animation: my-products-shimmer 1.4s ease-in-out infinite;
}

.my-products-skeleton__image {
  aspect-ratio: 4 / 3;
}

.my-products-skeleton__line {
  height: 11px;
  margin: 16px 17px 0;
  border-radius: 999px;
}

.my-products-skeleton__line--short {
  width: 48%;
  margin-top: 10px;
}

@keyframes my-products-shimmer {
  to {
    background-position: -200% 0;
  }
}

.owner-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
}

.owner-action {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 7px;
  border: 1px solid transparent;
  border-radius: 7px;
  color: var(--ink-soft);
  background: transparent;
  font-size: 11px;
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
}

.owner-action:hover:not(:disabled) {
  color: var(--green);
  background: var(--green-soft);
}

.owner-action--primary {
  color: var(--green);
}

.owner-action--danger:hover:not(:disabled) {
  color: var(--danger);
  background: var(--danger-soft);
}

.owner-action:disabled {
  opacity: 0.5;
  cursor: wait;
}

.my-products-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  margin-top: 30px;
  color: var(--ink-soft);
  font-size: 12px;
}

@media (max-width: 900px) {
  .my-products-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .my-products-page {
    padding-top: 30px;
  }

  .my-products-head {
    align-items: flex-start;
    flex-direction: column;
  }

  .my-products-head .btn {
    width: 100%;
  }

  .my-products-grid {
    grid-template-columns: 1fr;
  }
}
</style>
