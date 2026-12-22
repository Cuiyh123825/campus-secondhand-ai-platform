<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ChevronLeft, ChevronRight, RefreshCw } from 'lucide-vue-next'
import OrderStatusBadge from '@/components/OrderStatusBadge.vue'
import SmartImage from '@/components/SmartImage.vue'
import StatePanel from '@/components/StatePanel.vue'
import { orderApi } from '@/services/order'
import { ApiError } from '@/services/http'
import type { OrderRole, OrderStatus, OrderSummary } from '@/types/api'
import { conditionLabel, formatDateTime, formatPrice } from '@/utils/format'
import { ORDER_ROLE_LABELS, ORDER_STATUS_OPTIONS, orderDeadlineText } from '@/utils/order'

const props = defineProps<{ role: OrderRole }>()

const pageSize = 10
const orders = ref<OrderSummary[]>([])
const loading = ref(false)
const errorMessage = ref('')
const statusFilter = ref<OrderStatus | ''>('')
const page = ref(1)
const total = ref(0)

const isBuyer = computed(() => props.role === 'BUYER')
const pageTitle = computed(() => (isBuyer.value ? '我的购买' : '我的出售'))
const pageDescription = computed(() =>
  isBuyer.value
    ? '查看已申请购买的订单、卖家确认进度和待处理的交接。'
    : '查看买家发起的购买申请，及时确认、交接或取消。',
)
const emptyTitle = computed(() => (isBuyer.value ? '还没有购买订单' : '还没有出售订单'))
const emptyDescription = computed(() =>
  statusFilter.value
    ? '该状态下暂无订单，可以切换状态筛选。'
    : isBuyer.value
      ? '在商品详情页申请购买后，订单会出现在这里。'
      : '当买家对你的商品提交购买申请后，订单会出现在这里。',
)
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))
const hasPagination = computed(() => total.value > pageSize)

function counterpartyText(order: OrderSummary): string {
  return isBuyer.value
    ? `${ORDER_ROLE_LABELS.SELLER}：${order.sellerNickname}`
    : `${ORDER_ROLE_LABELS.BUYER}：${order.buyerNickname}`
}

async function loadOrders(): Promise<void> {
  loading.value = true
  errorMessage.value = ''
  try {
    const result = await orderApi.listOrders({
      role: props.role,
      status: statusFilter.value || undefined,
      page: page.value,
      size: pageSize,
    })
    orders.value = result.records
    total.value = result.total
    page.value = result.page
  } catch (error) {
    errorMessage.value =
      error instanceof ApiError ? error.message : '订单列表加载失败，请稍后再试。'
  } finally {
    loading.value = false
  }
}

function changeFilter(): void {
  page.value = 1
  void loadOrders()
}

function changePage(nextPage: number): void {
  if (nextPage < 1 || nextPage > totalPages.value || nextPage === page.value || loading.value) {
    return
  }
  page.value = nextPage
  void loadOrders()
}

watch(
  () => props.role,
  () => {
    page.value = 1
    statusFilter.value = ''
    void loadOrders()
  },
)

onMounted(() => {
  void loadOrders()
})
</script>

<template>
  <section class="orders-page container">
    <header class="orders-page__head">
      <div>
        <p class="orders-page__eyebrow">交易管理</p>
        <h1>{{ pageTitle }}</h1>
        <p class="orders-page__description">{{ pageDescription }}</p>
      </div>
      <nav class="orders-tabs" aria-label="订单视角">
        <RouterLink :to="{ name: 'orders' }" class="orders-tab" active-class="orders-tab--active">
          我的购买
        </RouterLink>
        <RouterLink :to="{ name: 'sales' }" class="orders-tab" active-class="orders-tab--active">
          我的出售
        </RouterLink>
      </nav>
    </header>

    <div class="orders-toolbar">
      <label class="orders-filter">
        <span>订单状态</span>
        <select v-model="statusFilter" class="input" @change="changeFilter">
          <option value="">全部状态</option>
          <option v-for="item in ORDER_STATUS_OPTIONS" :key="item.value" :value="item.value">
            {{ item.label }}
          </option>
        </select>
      </label>
      <p class="orders-toolbar__count">
        共 {{ total }} 笔订单
      </p>
    </div>

    <StatePanel
      v-if="loading && !orders.length"
      tone="info"
      title="正在加载订单"
      description="请稍候，正在获取最新的订单状态。"
    />

    <StatePanel
      v-else-if="errorMessage"
      tone="error"
      title="订单加载失败"
      :description="errorMessage"
      action-label="重新加载"
      @action="loadOrders"
    />

    <StatePanel
      v-else-if="!orders.length"
      :title="emptyTitle"
      :description="emptyDescription"
    />

    <template v-else>
      <div class="order-list" :aria-busy="loading">
        <RouterLink
          v-for="order in orders"
          :key="order.id"
          class="order-card"
          :to="{ name: 'order-detail', params: { id: order.id } }"
        >
          <SmartImage class="order-card__cover" :src="order.productCover" :alt="order.productTitle" />
          <div class="order-card__body">
            <div class="order-card__top">
              <div>
                <p class="order-card__number">订单号 {{ order.orderNo }}</p>
                <h2>{{ order.productTitle }}</h2>
              </div>
              <OrderStatusBadge :status="order.status" />
            </div>

            <p class="order-card__party">
              {{ counterpartyText(order) }}
              <span class="order-card__dot">·</span>
              {{ conditionLabel(order.productCondition) }}
            </p>

            <div class="order-card__bottom">
              <div>
                <strong class="order-card__price">{{ formatPrice(order.productPrice) }}</strong>
                <span class="order-card__time">下单于 {{ formatDateTime(order.createdAt) }}</span>
              </div>
              <span v-if="orderDeadlineText(order)" class="order-card__deadline">
                {{ orderDeadlineText(order) }}
              </span>
            </div>
          </div>
          <ChevronRight class="order-card__arrow" :size="19" aria-hidden="true" />
        </RouterLink>
      </div>

      <div v-if="hasPagination" class="orders-pager" aria-label="订单分页">
        <button
          type="button"
          class="btn btn--ghost btn--sm"
          :disabled="page <= 1 || loading"
          @click="changePage(page - 1)"
        >
          <ChevronLeft :size="15" /> 上一页
        </button>
        <span>第 {{ page }} / {{ totalPages }} 页</span>
        <button
          type="button"
          class="btn btn--ghost btn--sm"
          :disabled="page >= totalPages || loading"
          @click="changePage(page + 1)"
        >
          下一页 <ChevronRight :size="15" />
        </button>
        <RefreshCw v-if="loading" class="orders-pager__loading" :size="14" aria-hidden="true" />
      </div>
    </template>
  </section>
</template>

<style scoped>
.orders-page {
  padding-top: 2rem;
  padding-bottom: 4rem;
}

.orders-page__head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1.25rem;
}

.orders-page__eyebrow {
  margin: 0 0 0.25rem;
  color: var(--accent-strong);
  font-size: 0.78rem;
  font-weight: 800;
  letter-spacing: 0.08em;
}

.orders-page__head h1 {
  margin: 0;
  font-size: clamp(1.6rem, 4vw, 2.1rem);
  line-height: 1.2;
}

.orders-page__description {
  margin: 0.45rem 0 0;
  color: var(--ink-soft);
  font-size: 0.92rem;
  line-height: 1.7;
}

.orders-tabs {
  display: inline-flex;
  padding: 0.25rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.orders-tab {
  padding: 0.5rem 0.9rem;
  border-radius: var(--radius-sm);
  color: var(--ink-soft);
  font-size: 0.86rem;
  font-weight: 600;
  text-decoration: none;
}

.orders-tab--active {
  color: var(--surface);
  background: var(--accent);
}

.orders-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 0.8rem;
  margin-bottom: 1rem;
}

.orders-filter {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  color: var(--ink-soft);
  font-size: 0.84rem;
  font-weight: 600;
}

.orders-filter .input {
  min-width: 12rem;
}

.orders-toolbar__count {
  margin: 0;
  color: var(--ink-faint);
  font-size: 0.84rem;
}

.order-list {
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
}

.order-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
  color: inherit;
  text-decoration: none;
  transition:
    border-color 0.15s ease,
    box-shadow 0.15s ease,
    transform 0.15s ease;
}

.order-card:hover {
  border-color: color-mix(in srgb, var(--accent) 32%, var(--line));
  box-shadow: var(--shadow-menu);
  transform: translateY(-1px);
}

.order-card__cover {
  width: 84px;
  height: 84px;
  flex: 0 0 84px;
  border-radius: var(--radius-md);
  overflow: hidden;
  background: var(--surface-muted);
}

.order-card__body {
  min-width: 0;
  flex: 1;
}

.order-card__top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
}

.order-card__number {
  margin: 0 0 0.25rem;
  color: var(--ink-faint);
  font-family: var(--font-mono);
  font-size: 0.74rem;
}

.order-card h2 {
  margin: 0;
  overflow: hidden;
  font-size: 1rem;
  font-weight: 700;
  line-height: 1.45;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.order-card__party {
  margin: 0.4rem 0 0;
  color: var(--ink-soft);
  font-size: 0.84rem;
}

.order-card__dot {
  margin: 0 0.35rem;
  color: var(--ink-faint);
}

.order-card__bottom {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 0.8rem;
  margin-top: 0.65rem;
}

.order-card__price {
  color: var(--accent-strong);
  font-size: 1.05rem;
}

.order-card__time {
  display: block;
  margin-top: 0.15rem;
  color: var(--ink-faint);
  font-size: 0.76rem;
}

.order-card__deadline {
  color: var(--warning);
  font-size: 0.78rem;
  text-align: right;
}

.order-card__arrow {
  flex: 0 0 auto;
  color: var(--ink-faint);
}

.orders-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  margin-top: 1.5rem;
  color: var(--ink-soft);
  font-size: 0.84rem;
}

.orders-pager__loading {
  animation: orders-spin 1s linear infinite;
}

@keyframes orders-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 560px) {
  .order-card {
    align-items: flex-start;
    gap: 0.75rem;
  }

  .order-card__cover {
    width: 64px;
    height: 64px;
    flex-basis: 64px;
  }

  .order-card__arrow {
    display: none;
  }

  .order-card__bottom {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.4rem;
  }

  .order-card__deadline {
    text-align: left;
  }
}
</style>
