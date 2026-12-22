<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ArrowLeft, MessageCircle, RefreshCw, Send } from 'lucide-vue-next'
import OrderActionButtons from '@/components/OrderActionButtons.vue'
import OrderStatusBadge from '@/components/OrderStatusBadge.vue'
import ReviewPanel from '@/components/ReviewPanel.vue'
import SmartImage from '@/components/SmartImage.vue'
import StatePanel from '@/components/StatePanel.vue'
import { orderApi } from '@/services/order'
import { ApiError } from '@/services/http'
import { useAuthStore } from '@/stores/auth'
import { useNotificationStore } from '@/stores/notification'
import { useToastStore } from '@/stores/toast'
import type { OrderAction, OrderDetail, OrderMessage } from '@/types/api'
import { conditionLabel, formatDateTime, formatPrice } from '@/utils/format'
import {
  isTerminalOrderStatus,
  newIdempotencyKey,
  orderActionLabel,
  orderDeadlineText,
  orderOperatorRoleLabel,
  orderStatusLabel,
} from '@/utils/order'

const props = defineProps<{ id: string }>()

const auth = useAuthStore()
const notificationStore = useNotificationStore()
const toast = useToastStore()

const orderId = computed(() => Number(props.id))
const order = ref<OrderDetail | null>(null)
const loading = ref(true)
const errorMessage = ref('')
const actionBusy = ref<OrderAction | null>(null)
const modalAction = ref<OrderAction | null>(null)
const cancelReason = ref('')
const cancelError = ref('')

const messages = ref<OrderMessage[]>([])
const messagesLoading = ref(false)
const messagesError = ref('')
const messageTotal = ref(0)
const messagePage = ref(1)
const messageSize = 20
const messageContent = ref('')
const messageError = ref('')
const messageSending = ref(false)

const isTerminal = computed(() => (order.value ? isTerminalOrderStatus(order.value.status) : false))
const hasMoreMessages = computed(() => messagePage.value > 1)
const statusHint = computed(() => {
  switch (order.value?.status) {
    case 'PENDING_SELLER':
      return '等待卖家确认。确认前买家仍可取消。'
    case 'CONFIRMED':
      return '订单已确认，请按约定完成交接；交接前双方可取消。'
    case 'HANDED_OVER':
      return '卖家已确认交付，等待买家确认收货。'
    case 'COMPLETED':
      return '交易已完成，商品已标记为已售出。'
    case 'CANCELLED':
      return '订单已取消，沟通记录仍会保留。'
    case 'EXPIRED':
      return '订单已超过处理时限，自动关闭。'
    default:
      return '查看订单状态与可执行操作。'
  }
})
const confirmTitle = computed(() =>
  modalAction.value ? orderActionLabel(modalAction.value) : '确认操作',
)
const confirmMessage = computed(() => {
  switch (modalAction.value) {
    case 'CANCEL':
      return '取消后订单将结束，商品会恢复在售（如仍处于锁定状态）。请填写取消原因。'
    case 'ACCEPT':
      return '接受后订单进入待交接状态，商品会为你保留。'
    case 'HANDOVER':
      return '确认已交付后，订单将进入待买家确认收货。'
    case 'COMPLETE':
      return '确认收货后订单完成，商品会标记为已售出。'
    default:
      return '确认执行此操作？'
  }
})
const isBuyer = computed(() => Boolean(order.value && auth.user?.id === order.value.buyerId))
const backTo = computed(() => (isBuyer.value ? '/orders' : '/sales'))

function closeModal(): void {
  if (actionBusy.value) {
    return
  }
  modalAction.value = null
  cancelReason.value = ''
  cancelError.value = ''
}

function requestAction(action: OrderAction): void {
  if (actionBusy.value) {
    return
  }
  modalAction.value = action
  cancelReason.value = ''
  cancelError.value = ''
}

function errorText(error: unknown, fallback: string): string {
  return error instanceof ApiError ? error.message : fallback
}

async function loadMessages(reset = false): Promise<void> {
  if (!Number.isFinite(orderId.value)) {
    return
  }
  messagesLoading.value = true
  messagesError.value = ''
  try {
    if (reset) {
      const first = await orderApi.listMessages(orderId.value, { page: 1, size: messageSize })
      const lastPage = Math.max(1, Math.ceil(first.total / messageSize))
      if (lastPage === 1) {
        messages.value = first.records
        messageTotal.value = first.total
        messagePage.value = 1
      } else {
        const latest = await orderApi.listMessages(orderId.value, {
          page: lastPage,
          size: messageSize,
        })
        messages.value = latest.records
        messageTotal.value = latest.total
        messagePage.value = latest.page
      }
      return
    }
    if (messagePage.value <= 1) {
      return
    }
    const previous = await orderApi.listMessages(orderId.value, {
      page: messagePage.value - 1,
      size: messageSize,
    })
    messages.value = [...previous.records, ...messages.value]
    messageTotal.value = previous.total
    messagePage.value = previous.page
  } catch (error) {
    messagesError.value = errorText(error, '订单沟通加载失败，请稍后再试。')
  } finally {
    messagesLoading.value = false
  }
}

async function loadOrder(): Promise<void> {
  if (!Number.isFinite(orderId.value)) {
    loading.value = false
    errorMessage.value = '订单编号无效。'
    return
  }
  loading.value = true
  errorMessage.value = ''
  try {
    order.value = await orderApi.getOrder(orderId.value)
    await loadMessages(true)
  } catch (error) {
    errorMessage.value = errorText(error, '订单详情加载失败，请稍后再试。')
  } finally {
    loading.value = false
  }
}

async function performAction(action: OrderAction): Promise<void> {
  if (!order.value || actionBusy.value) {
    return
  }
  if (action === 'CANCEL' && !cancelReason.value.trim()) {
    cancelError.value = '请填写取消原因。'
    return
  }
  if (action === 'CANCEL' && cancelReason.value.trim().length > 200) {
    cancelError.value = '取消原因不能超过 200 个字。'
    return
  }

  actionBusy.value = action
  modalAction.value = null
  try {
    const key = newIdempotencyKey()
    let updated: OrderDetail
    if (action === 'ACCEPT') {
      updated = await orderApi.acceptOrder(order.value.id, key)
    } else if (action === 'CANCEL') {
      updated = await orderApi.cancelOrder(order.value.id, cancelReason.value.trim(), key)
    } else if (action === 'HANDOVER') {
      updated = await orderApi.handoverOrder(order.value.id, key)
    } else {
      updated = await orderApi.completeOrder(order.value.id, key)
    }
    order.value = updated
    toast.push(orderActionSuccessText(action), 'success')
    cancelReason.value = ''
    cancelError.value = ''
    await loadMessages(true)
    await notificationStore.refreshUnread()
  } catch (error) {
    toast.push(errorText(error, '订单操作失败，请稍后再试。'), 'error')
  } finally {
    actionBusy.value = null
  }
}

function orderActionSuccessText(action: OrderAction): string {
  switch (action) {
    case 'ACCEPT':
      return '已接受订单，等待双方完成交接。'
    case 'CANCEL':
      return '订单已取消。'
    case 'HANDOVER':
      return '已确认交付，等待买家确认收货。'
    case 'COMPLETE':
      return '已确认收货，交易完成。'
    default:
      return '订单操作成功。'
  }
}

async function loadMoreMessages(): Promise<void> {
  if (messagesLoading.value || !hasMoreMessages.value) {
    return
  }
  await loadMessages(false)
}

async function sendMessage(): Promise<void> {
  if (!order.value || messageSending.value) {
    return
  }
  const content = messageContent.value.trim()
  if (!content) {
    messageError.value = '请输入消息内容。'
    return
  }
  if (content.length > 500) {
    messageError.value = '消息不能超过 500 个字。'
    return
  }
  messageSending.value = true
  messageError.value = ''
  try {
    await orderApi.sendMessage(order.value.id, content)
    messageContent.value = ''
    await loadMessages(true)
    await notificationStore.refreshUnread()
  } catch (error) {
    messageError.value = errorText(error, '消息发送失败，请稍后再试。')
  } finally {
    messageSending.value = false
  }
}

watch(
  () => props.id,
  () => {
    messages.value = []
    messageTotal.value = 0
    messagePage.value = 1
    void loadOrder()
  },
)

onMounted(() => {
  void loadOrder()
})
</script>

<template>
  <section class="order-detail-page container">
    <div class="order-detail__top">
      <RouterLink :to="backTo" class="order-back">
        <ArrowLeft :size="15" /> 返回订单列表
      </RouterLink>
      <button type="button" class="btn btn--ghost btn--sm" :disabled="loading" @click="loadOrder">
        <RefreshCw :size="14" :class="{ 'order-refresh--spin': loading }" /> 刷新
      </button>
    </div>

    <StatePanel
      v-if="loading && !order"
      tone="info"
      title="正在加载订单"
      description="请稍候，正在获取订单、状态记录和沟通消息。"
    />

    <StatePanel
      v-else-if="errorMessage"
      tone="error"
      title="订单加载失败"
      :description="errorMessage"
      action-label="重新加载"
      @action="loadOrder"
    />

    <template v-else-if="order">
      <header class="order-hero">
        <div class="order-hero__content">
          <p class="order-eyebrow">订单 {{ order.orderNo }}</p>
          <div class="order-hero__title">
            <h1>{{ order.productTitle }}</h1>
            <OrderStatusBadge :status="order.status" />
          </div>
          <p class="order-hero__hint">{{ statusHint }}</p>
          <div class="order-hero__meta">
            <span>买家：{{ order.buyerNickname }}</span>
            <span>卖家：{{ order.sellerNickname }}</span>
            <span>下单于 {{ formatDateTime(order.createdAt) }}</span>
          </div>
        </div>
        <div class="order-hero__price">
          <small>商品单价</small>
          <strong>{{ formatPrice(order.productPrice) }}</strong>
          <span>{{ conditionLabel(order.productCondition) }}</span>
        </div>
      </header>

      <div class="order-layout">
        <div class="order-main">
          <section class="order-panel">
            <div class="order-panel__head">
              <h2>订单信息</h2>
              <span v-if="orderDeadlineText(order)" class="order-deadline">
                {{ orderDeadlineText(order) }}
              </span>
            </div>
            <div class="order-product">
              <RouterLink
                class="order-product__cover"
                :to="{ name: 'product-detail', params: { id: order.productId } }"
              >
                <SmartImage :src="order.productCover" :alt="order.productTitle" />
              </RouterLink>
              <div>
                <RouterLink
                  class="order-product__title"
                  :to="{ name: 'product-detail', params: { id: order.productId } }"
                >
                  {{ order.productTitle }}
                </RouterLink>
                <p class="order-product__meta">
                  订单号 {{ order.orderNo }} · 更新于 {{ formatDateTime(order.updatedAt) }}
                </p>
              </div>
            </div>

            <dl class="order-info-grid">
              <div>
                <dt>买家</dt>
                <dd>{{ order.buyerNickname }}</dd>
              </div>
              <div>
                <dt>卖家</dt>
                <dd>{{ order.sellerNickname }}</dd>
              </div>
              <div>
                <dt>见面地点</dt>
                <dd>{{ order.meetPlace || '未约定' }}</dd>
              </div>
              <div>
                <dt>见面时间</dt>
                <dd>{{ order.meetTime ? formatDateTime(order.meetTime) : '未约定' }}</dd>
              </div>
              <div class="order-info-grid__wide">
                <dt>买家留言</dt>
                <dd>{{ order.buyerNote || '无' }}</dd>
              </div>
              <div v-if="order.cancelReason" class="order-info-grid__wide">
                <dt>取消原因</dt>
                <dd>{{ order.cancelReason }}</dd>
              </div>
            </dl>
          </section>

          <section class="order-panel">
            <div class="order-panel__head">
              <h2>订单操作</h2>
            </div>
            <p v-if="isTerminal" class="order-muted">该订单已结束，没有可执行的操作。</p>
            <template v-else>
              <p v-if="order.allowedActions.length" class="order-muted">
                操作按钮由订单服务端根据当前状态和你的身份返回。
              </p>
              <OrderActionButtons
                :actions="order.allowedActions"
                :busy="actionBusy !== null"
                @action="requestAction"
              />
              <p v-if="!order.allowedActions.length" class="order-muted">
                当前没有需要你执行的操作，请等待对方处理。
              </p>
            </template>
          </section>

          <ReviewPanel
            :order-id="order.id"
            :buyer-id="order.buyerId"
            :seller-id="order.sellerId"
            :status="order.status"
          />

          <section class="order-panel">
            <div class="order-panel__head">
              <h2>状态记录</h2>
            </div>
            <ol v-if="order.history.length" class="order-history">
              <li v-for="(item, index) in order.history" :key="`${item.createdAt}-${index}`">
                <span class="order-history__dot" aria-hidden="true"></span>
                <div>
                  <p class="order-history__transition">
                    {{ item.fromStatus ? orderStatusLabel(item.fromStatus) : '创建订单' }}
                    <span aria-hidden="true">→</span>
                    {{ orderStatusLabel(item.toStatus) }}
                  </p>
                  <p class="order-history__meta">
                    {{ orderOperatorRoleLabel(item.operatorRole) }} · {{ formatDateTime(item.createdAt) }}
                  </p>
                  <p v-if="item.reason" class="order-history__reason">{{ item.reason }}</p>
                </div>
              </li>
            </ol>
            <p v-else class="order-muted">暂无状态记录。</p>
          </section>
        </div>

        <aside class="order-side">
          <section class="order-panel order-chat">
            <div class="order-panel__head">
              <h2><MessageCircle :size="18" /> 订单沟通</h2>
              <span v-if="messageTotal" class="order-chat__count">共 {{ messageTotal }} 条</span>
            </div>

            <div class="order-chat__messages" :aria-busy="messagesLoading">
              <StatePanel
                v-if="messagesError"
                tone="error"
                title="消息加载失败"
                :description="messagesError"
                action-label="重试"
                @action="loadMessages(true)"
              />
              <p v-else-if="messagesLoading && !messages.length" class="order-muted">
                正在加载消息…
              </p>
              <p v-else-if="!messages.length" class="order-muted">
                还没有订单消息，可在下方与对方沟通。
              </p>
              <template v-else>
                <div
                  v-for="message in messages"
                  :key="message.id"
                  class="order-message"
                  :class="{ 'order-message--mine': message.senderId === auth.user?.id }"
                >
                  <p class="order-message__meta">
                    {{ message.senderNickname }} · {{ formatDateTime(message.createdAt) }}
                  </p>
                  <p class="order-message__content">{{ message.content }}</p>
                </div>
              </template>
            </div>

            <button
              v-if="hasMoreMessages"
              type="button"
              class="btn btn--ghost btn--sm order-chat__more"
              :disabled="messagesLoading"
              @click="loadMoreMessages"
            >
              {{ messagesLoading ? '加载中…' : '加载更早消息' }}
            </button>

            <form v-if="!isTerminal" class="order-chat__form" @submit.prevent="sendMessage">
              <label class="order-chat__label" for="order-message">发送消息</label>
              <textarea
                id="order-message"
                v-model="messageContent"
                class="order-chat__input"
                rows="3"
                maxlength="500"
                placeholder="约定见面时间、地点或说明交易细节"
              ></textarea>
              <p v-if="messageError" class="order-chat__error" role="alert">{{ messageError }}</p>
              <div class="order-chat__actions">
                <span>{{ messageContent.length }} / 500</span>
                <button
                  type="submit"
                  class="btn btn--primary btn--sm"
                  :disabled="messageSending"
                >
                  <Send :size="14" /> {{ messageSending ? '发送中…' : '发送' }}
                </button>
              </div>
            </form>
            <p v-else class="order-chat__closed">订单已结束，沟通记录保留但不能再发送消息。</p>
          </section>
        </aside>
      </div>

      <div
        v-if="modalAction"
        class="order-modal"
        role="dialog"
        aria-modal="true"
        :aria-label="confirmTitle"
        @click.self="closeModal"
      >
        <div class="order-modal__card">
          <h2>{{ confirmTitle }}</h2>
          <p>{{ confirmMessage }}</p>
          <template v-if="modalAction === 'CANCEL'">
            <label for="cancel-reason">取消原因</label>
            <textarea
              id="cancel-reason"
              v-model="cancelReason"
              class="order-modal__textarea"
              rows="3"
              maxlength="200"
              placeholder="请说明取消原因"
            ></textarea>
            <p v-if="cancelError" class="order-chat__error" role="alert">{{ cancelError }}</p>
            <p class="order-modal__count">{{ cancelReason.length }} / 200</p>
          </template>
          <div class="order-modal__actions">
            <button type="button" class="btn btn--ghost" :disabled="actionBusy !== null" @click="closeModal">
              再想想
            </button>
            <button
              type="button"
              class="btn btn--primary"
              :class="{ 'btn--danger': modalAction === 'CANCEL' }"
              :disabled="actionBusy !== null"
              @click="performAction(modalAction)"
            >
              {{ actionBusy ? '处理中…' : orderActionLabel(modalAction) }}
            </button>
          </div>
        </div>
      </div>
    </template>
  </section>
</template>

<style scoped>
.order-detail-page {
  padding-top: 1.5rem;
  padding-bottom: 4rem;
}

.order-detail__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1rem;
}

.order-back {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  color: var(--ink-soft);
  font-size: 0.86rem;
  font-weight: 600;
  text-decoration: none;
}

.order-back:hover {
  color: var(--accent-strong);
}

.order-refresh--spin {
  animation: order-spin 1s linear infinite;
}

@keyframes order-spin {
  to {
    transform: rotate(360deg);
  }
}

.order-hero {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.2rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  background:
    linear-gradient(135deg, color-mix(in srgb, var(--accent) 9%, var(--surface)), var(--surface));
}

.order-eyebrow {
  margin: 0 0 0.3rem;
  color: var(--ink-faint);
  font-family: var(--font-mono);
  font-size: 0.75rem;
}

.order-hero__title {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.7rem;
}

.order-hero__title h1 {
  margin: 0;
  font-size: clamp(1.2rem, 3vw, 1.6rem);
  line-height: 1.35;
}

.order-hero__hint {
  margin: 0.55rem 0 0;
  color: var(--ink-soft);
  font-size: 0.9rem;
  line-height: 1.7;
}

.order-hero__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem 1rem;
  margin-top: 0.75rem;
  color: var(--ink-faint);
  font-size: 0.8rem;
}

.order-hero__price {
  display: flex;
  flex: 0 0 auto;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.25rem;
  text-align: right;
}

.order-hero__price small,
.order-hero__price span {
  color: var(--ink-faint);
  font-size: 0.78rem;
}

.order-hero__price strong {
  color: var(--accent-strong);
  font-size: 1.5rem;
}

.order-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(300px, 0.85fr);
  gap: 1rem;
  align-items: start;
  margin-top: 1rem;
}

.order-main {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  min-width: 0;
}

.order-panel {
  padding: 1rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.order-panel__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.8rem;
}

.order-panel__head h2 {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  margin: 0;
  font-size: 1rem;
}

.order-deadline {
  color: var(--warning);
  font-size: 0.78rem;
}

.order-product {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.order-product__cover {
  width: 70px;
  height: 70px;
  flex: 0 0 70px;
  border-radius: var(--radius-md);
  overflow: hidden;
  background: var(--surface-muted);
}

.order-product__title {
  color: var(--ink);
  font-weight: 700;
  text-decoration: none;
}

.order-product__title:hover {
  color: var(--accent-strong);
}

.order-product__meta {
  margin: 0.35rem 0 0;
  color: var(--ink-faint);
  font-size: 0.78rem;
}

.order-info-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem 1rem;
  margin: 1rem 0 0;
}

.order-info-grid__wide {
  grid-column: 1 / -1;
}

.order-info-grid dt {
  color: var(--ink-faint);
  font-size: 0.76rem;
}

.order-info-grid dd {
  margin: 0.2rem 0 0;
  color: var(--ink);
  font-size: 0.9rem;
  line-height: 1.6;
  overflow-wrap: anywhere;
}

.order-muted {
  margin: 0;
  color: var(--ink-soft);
  font-size: 0.88rem;
  line-height: 1.7;
}

.order-muted + :deep(.order-actions) {
  margin-top: 0.75rem;
}

.order-history {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.order-history li {
  display: flex;
  gap: 0.65rem;
}

.order-history__dot {
  width: 8px;
  height: 8px;
  flex: 0 0 8px;
  margin-top: 0.45rem;
  border-radius: 50%;
  background: var(--accent);
}

.order-history__transition {
  margin: 0;
  color: var(--ink);
  font-size: 0.88rem;
  font-weight: 600;
}

.order-history__meta {
  margin: 0.2rem 0 0;
  color: var(--ink-faint);
  font-size: 0.76rem;
}

.order-history__reason {
  margin: 0.25rem 0 0;
  color: var(--ink-soft);
  font-size: 0.82rem;
  line-height: 1.6;
}

.order-side {
  min-width: 0;
}

.order-chat__messages {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  max-height: 380px;
  overflow-y: auto;
  padding-right: 0.25rem;
}

.order-message {
  padding: 0.55rem 0.7rem;
  border-radius: var(--radius-md);
  background: var(--surface-muted);
}

.order-message--mine {
  background: color-mix(in srgb, var(--accent) 12%, var(--surface));
}

.order-message__meta {
  margin: 0;
  color: var(--ink-faint);
  font-size: 0.72rem;
}

.order-message__content {
  margin: 0.25rem 0 0;
  color: var(--ink);
  font-size: 0.86rem;
  line-height: 1.65;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.order-chat__count {
  color: var(--ink-faint);
  font-size: 0.78rem;
  white-space: nowrap;
}

.order-chat__more {
  margin-top: 0.6rem;
}

.order-chat__form {
  margin-top: 0.85rem;
  padding-top: 0.85rem;
  border-top: 1px solid var(--line);
}

.order-chat__label {
  display: block;
  margin-bottom: 0.35rem;
  color: var(--ink-soft);
  font-size: 0.8rem;
  font-weight: 600;
}

.order-chat__input,
.order-modal__textarea {
  width: 100%;
  resize: vertical;
  padding: 0.6rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--ink);
  font: inherit;
  font-size: 0.86rem;
  line-height: 1.6;
}

.order-chat__input:focus,
.order-modal__textarea:focus {
  border-color: var(--accent);
  outline: none;
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 16%, transparent);
}

.order-chat__error,
.order-modal__count {
  margin: 0.35rem 0 0;
  color: var(--danger);
  font-size: 0.78rem;
}

.order-modal__count {
  color: var(--ink-faint);
  text-align: right;
}

.order-chat__actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-top: 0.5rem;
  color: var(--ink-faint);
  font-size: 0.76rem;
}

.order-chat__closed {
  margin: 0.85rem 0 0;
  padding-top: 0.85rem;
  border-top: 1px solid var(--line);
  color: var(--ink-faint);
  font-size: 0.8rem;
  line-height: 1.6;
}

.order-modal {
  position: fixed;
  inset: 0;
  z-index: 60;
  display: grid;
  place-items: center;
  padding: 1rem;
  background: rgb(15 23 42 / 45%);
}

.order-modal__card {
  width: min(460px, 100%);
  padding: 1.15rem;
  border-radius: var(--radius-lg);
  background: var(--surface);
  box-shadow: var(--shadow-menu);
}

.order-modal__card h2 {
  margin: 0 0 0.5rem;
  font-size: 1.05rem;
}

.order-modal__card > p {
  margin: 0 0 0.8rem;
  color: var(--ink-soft);
  font-size: 0.88rem;
  line-height: 1.7;
}

.order-modal__card label {
  display: block;
  margin-bottom: 0.35rem;
  color: var(--ink-soft);
  font-size: 0.82rem;
  font-weight: 600;
}

.order-modal__actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.6rem;
  margin-top: 1rem;
}

.btn--danger {
  background: var(--danger);
  border-color: var(--danger);
  color: #fff;
}

@media (max-width: 860px) {
  .order-layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .order-hero {
    flex-direction: column;
  }

  .order-hero__price {
    align-items: flex-start;
    text-align: left;
  }

  .order-info-grid {
    grid-template-columns: 1fr;
  }
}
</style>
