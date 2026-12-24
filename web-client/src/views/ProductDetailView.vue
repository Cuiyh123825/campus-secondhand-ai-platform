<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowLeft,
  Archive,
  Edit3,
  Heart,
  LogIn,
  MessageCircle,
  Send,
  ShoppingBag,
  Sparkles,
  X,
} from 'lucide-vue-next'
import MessageThread from '@/components/MessageThread.vue'
import SmartImage from '@/components/SmartImage.vue'
import StatePanel from '@/components/StatePanel.vue'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import { marketApi } from '@/services/market'
import { orderApi } from '@/services/order'
import type { MessageTree, OrderDetail, ProductDetail } from '@/types/api'
import type { MessageReplyTarget } from '@/types/ui'
import { newIdempotencyKey, toLocalDateTime } from '@/utils/order'
import {
  conditionLabel,
  formatDateTime,
  formatPrice,
  initialOf,
  statusLabel,
} from '@/utils/format'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

const productId = computed(() => Number(route.params.id))
const product = ref<ProductDetail | null>(null)
const messages = ref<MessageTree>({ roots: [] })
const loading = ref(true)
const error = ref('')
const messagesError = ref('')
const favorited = ref(false)
const favoriteCount = ref(0)
const favoriteSaving = ref(false)
const statusSaving = ref(false)
const messageText = ref('')
const messageError = ref('')
const messageSending = ref(false)
const replyTarget = ref<MessageReplyTarget | null>(null)
const messageInput = ref<HTMLTextAreaElement | null>(null)
const orderFormOpen = ref(false)
const orderSubmitting = ref(false)
const orderError = ref('')
const orderIdempotencyKey = ref(newIdempotencyKey())
const createdOrder = ref<OrderDetail | null>(null)
const orderForm = ref({
  meetPlace: '',
  meetTime: '',
  buyerNote: '',
})

const canManage = computed(() => {
  if (!product.value || !auth.user) {
    return false
  }
  return auth.user.id === product.value.userId || auth.isAdmin
})
const isOwner = computed(() => Boolean(product.value && auth.user?.id === product.value.userId))
const canEdit = computed(
  () =>
    canManage.value &&
    Boolean(product.value) &&
    (product.value?.status === 'ON_SALE' || product.value?.status === 'OFF_SHELF'),
)
const messageCount = computed(() =>
  messages.value.roots.reduce((total, root) => total + 1 + root.children.length, 0),
)
const messageLength = computed(() => Array.from(messageText.value).length)
const canSendMessage = computed(
  () => Boolean(messageText.value.trim()) && !messageSending.value && Boolean(product.value?.status === 'ON_SALE'),
)

function messageOf(value: unknown, fallback: string): string {
  return value instanceof Error ? value.message : fallback
}

async function loadFavoriteState(): Promise<void> {
  if (!auth.isAuthenticated) {
    favorited.value = false
    return
  }
  try {
    if (!auth.user) {
      await auth.restore()
    }
    for (let page = 1; page <= 10; page += 1) {
      const result = await marketApi.listFavorites(page, 50)
      if (result.records.some((item) => item.id === productId.value)) {
        favorited.value = true
        break
      }
      if (result.records.length < 50 || page * 50 >= result.total) {
        break
      }
    }
  } catch {
    favorited.value = false
  }
}

async function loadMessages(): Promise<void> {
  messagesError.value = ''
  if (!product.value) {
    return
  }
  try {
    messages.value = await marketApi.getMessages(productId.value)
  } catch (caught) {
    messages.value = { roots: [] }
    messagesError.value = messageOf(caught, '留言暂时没有加载出来')
  }
}

async function loadProduct(): Promise<void> {
  loading.value = true
  error.value = ''
  if (!Number.isFinite(productId.value) || productId.value <= 0) {
    loading.value = false
    error.value = '商品链接不正确'
    return
  }
  try {
    product.value = await marketApi.getProduct(productId.value)
    favoriteCount.value = product.value.favoriteCount
    await Promise.all([loadMessages(), loadFavoriteState()])
  } catch (caught) {
    error.value = messageOf(caught, '这件闲置暂时看不到了，可能已经下架')
  } finally {
    loading.value = false
  }
}

async function toggleFavorite(): Promise<void> {
  if (!product.value || favoriteSaving.value) {
    return
  }
  if (!auth.isAuthenticated) {
    toast.push('登录后就可以收藏这件闲置', 'info')
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  favoriteSaving.value = true
  try {
    const state = favorited.value
      ? await marketApi.unfavoriteProduct(productId.value)
      : await marketApi.favoriteProduct(productId.value)
    favorited.value = state.favorited
    favoriteCount.value = state.favoriteCount
    toast.push(state.favorited ? '已收进你的收藏' : '已取消收藏', state.favorited ? 'success' : 'info')
  } catch (caught) {
    toast.push(messageOf(caught, '收藏操作没有成功'), 'error')
  } finally {
    favoriteSaving.value = false
  }
}

async function offShelf(): Promise<void> {
  if (!product.value || statusSaving.value) {
    return
  }
  statusSaving.value = true
  try {
    await marketApi.changeProductStatus(productId.value, 'OFF_SHELF')
    toast.push('已下架，你可以在「我的商品」重新上架', 'success')
    await router.push({ name: 'my-products' })
  } catch (caught) {
    toast.push(messageOf(caught, '下架操作没有成功'), 'error')
  } finally {
    statusSaving.value = false
  }
}

function chooseReply(target: MessageReplyTarget): void {
  if (!auth.isAuthenticated) {
    void router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  replyTarget.value = target
  void nextTick(() => messageInput.value?.focus())
}

function cancelReply(): void {
  replyTarget.value = null
}

async function sendMessage(): Promise<void> {
  if (!product.value) {
    return
  }
  messageError.value = ''
  const content = messageText.value.trim()
  if (!content) {
    messageError.value = '先写一点想说的话'
    return
  }
  if (content.length > 500) {
    messageError.value = '留言不能超过 500 个字符'
    return
  }
  if (!auth.isAuthenticated) {
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  messageSending.value = true
  try {
    await marketApi.createMessage(productId.value, {
      content,
      rootId: replyTarget.value?.rootId,
      replyToUserId: replyTarget.value?.replyToUserId,
    })
    messageText.value = ''
    replyTarget.value = null
    toast.push('留言已经发布', 'success')
    await loadMessages()
  } catch (caught) {
    messageError.value = messageOf(caught, '留言发送失败，请稍后再试')
  } finally {
    messageSending.value = false
  }
}

async function goLogin(): Promise<void> {
  await router.push({ name: 'login', query: { redirect: route.fullPath } })
}

function resetOrderForm(): void {
  orderForm.value = { meetPlace: '', meetTime: '', buyerNote: '' }
  orderError.value = ''
}

function scrollToOrderForm(): void {
  void nextTick(() => {
    document.getElementById('order-form')?.scrollIntoView?.({ behavior: 'smooth', block: 'start' })
  })
}

async function startOrder(): Promise<void> {
  if (!product.value || product.value.status !== 'ON_SALE') {
    return
  }
  if (isOwner.value) {
    return
  }
  if (!auth.isAuthenticated) {
    toast.push('登录后就可以申请购买这件闲置。', 'info')
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  if (auth.isAdmin) {
    toast.push('管理员账号不参与购买。', 'info')
    return
  }
  if (!orderFormOpen.value) {
    orderFormOpen.value = true
    orderIdempotencyKey.value = newIdempotencyKey()
    resetOrderForm()
  }
  scrollToOrderForm()
}

function cancelOrderForm(): void {
  if (orderSubmitting.value) {
    return
  }
  orderFormOpen.value = false
  resetOrderForm()
  orderIdempotencyKey.value = newIdempotencyKey()
}

async function submitOrder(): Promise<void> {
  if (!product.value || orderSubmitting.value) {
    return
  }
  if (!auth.isAuthenticated) {
    await router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  if (product.value.status !== 'ON_SALE') {
    orderError.value = '这件商品当前不可购买，请刷新页面查看最新状态。'
    return
  }

  const meetPlace = orderForm.value.meetPlace.trim()
  const meetTime = orderForm.value.meetTime.trim()
  const buyerNote = orderForm.value.buyerNote.trim()
  if (meetPlace.length > 200) {
    orderError.value = '见面地点不能超过 200 个字。'
    return
  }
  if (buyerNote.length > 500) {
    orderError.value = '给卖家的留言不能超过 500 个字。'
    return
  }
  let normalizedMeetTime: string | null = null
  if (meetTime) {
    normalizedMeetTime = toLocalDateTime(meetTime)
    if (!normalizedMeetTime) {
      orderError.value = '见面时间格式不正确。'
      return
    }
    if (new Date(normalizedMeetTime).getTime() <= Date.now()) {
      orderError.value = '见面时间需要晚于当前时间。'
      return
    }
  }

  orderSubmitting.value = true
  orderError.value = ''
  try {
    const order = await orderApi.createOrder(
      {
        productId: product.value.id,
        meetPlace: meetPlace || null,
        meetTime: normalizedMeetTime,
        buyerNote: buyerNote || null,
      },
      orderIdempotencyKey.value,
    )
    createdOrder.value = order
    orderFormOpen.value = false
    resetOrderForm()
    orderIdempotencyKey.value = newIdempotencyKey()
    product.value = { ...product.value, status: 'RESERVED' as const }
    toast.push('购买申请已提交，等待卖家确认。', 'success')
  } catch (caught) {
    orderError.value = messageOf(caught, '购买申请没有提交成功，请稍后再试。')
  } finally {
    orderSubmitting.value = false
  }
}

onMounted(loadProduct)
</script>

<template>
  <div class="product-detail">
    <div class="container">
      <nav class="detail-crumb" aria-label="面包屑">
        <RouterLink :to="{ name: 'home' }"><ArrowLeft :size="13" /> 首页</RouterLink>
        <span>/</span>
        <RouterLink :to="{ name: 'market' }">商品</RouterLink>
        <span v-if="product">/</span>
        <span v-if="product" class="detail-crumb__current">{{ product.title }}</span>
      </nav>

      <div v-if="loading" class="detail-loading" aria-label="正在加载商品">
        <div class="detail-loading__media"></div>
        <div class="detail-loading__body">
          <div class="detail-loading__line detail-loading__line--short"></div>
          <div class="detail-loading__line"></div>
          <div class="detail-loading__line"></div>
          <div class="detail-loading__line detail-loading__line--price"></div>
        </div>
      </div>

      <StatePanel
        v-else-if="error || !product"
        tone="error"
        title="这件闲置暂时看不到了"
        :description="error || '可能已经下架或被删除，去商品页看看其他闲置吧。'"
        action-label="回到商品列表"
        @action="router.push({ name: 'market' })"
      />

      <template v-else>
        <div class="detail-hero">
          <div class="detail-media">
            <SmartImage :src="product.coverImage" :alt="product.title" />
          </div>

          <div class="detail-info">
            <div class="detail-info__top">
              <div class="detail-tags">
                <span class="chip">{{ conditionLabel(product.condition) }}</span>
                <span class="chip">{{ product.categoryName || '未分类' }}</span>
                <span v-if="product.status !== 'ON_SALE'" class="chip">{{ statusLabel(product.status) }}</span>
              </div>
              <span v-if="isOwner" class="detail-owner">你发布的商品</span>
            </div>

            <h1>{{ product.title }}</h1>

            <div class="detail-price-row">
              <strong class="detail-price">{{ formatPrice(product.price) }}</strong>
              <del v-if="product.originalPrice" class="detail-original">
                原价 {{ formatPrice(product.originalPrice) }}
              </del>
            </div>

            <dl class="detail-facts">
              <div>
                <dt>卖家</dt>
                <dd><span class="detail-avatar">{{ initialOf(product.sellerNickname) }}</span>{{ product.sellerNickname }}</dd>
              </div>
              <div>
                <dt>发布日期</dt>
                <dd>{{ formatDateTime(product.createdAt) }}</dd>
              </div>
              <div>
                <dt>最近更新</dt>
                <dd>{{ formatDateTime(product.updatedAt) }}</dd>
              </div>
            </dl>

            <div class="detail-actions">
              <button
                type="button"
                class="btn btn--lg detail-favorite"
                :class="{ 'detail-favorite--active': favorited }"
                :disabled="favoriteSaving"
                @click="toggleFavorite"
              >
                <Heart :size="16" :fill="favorited ? 'currentColor' : 'none'" />
                {{ favorited ? '已收藏' : '收藏' }}
                <span class="detail-favorite__count">{{ favoriteCount }}</span>
              </button>
              <button
                v-if="product.status === 'ON_SALE' && !isOwner && !auth.isAdmin"
                type="button"
                class="btn btn--primary btn--lg"
                @click="startOrder"
              >
                <ShoppingBag :size="16" />
                {{ orderFormOpen ? '填写购买信息' : auth.isAuthenticated ? '申请购买' : '登录后购买' }}
              </button>
              <a class="btn btn--ghost btn--lg" href="#messages">
                <MessageCircle :size="16" /> 留言咨询
              </a>
              <RouterLink
                class="btn btn--ghost btn--lg"
                :to="{
                  name: 'ai-copywriting',
                  query: {
                    name: product.title,
                    condition: product.condition,
                    purchasePrice: product.originalPrice ?? product.price,
                    categoryId: product.categoryId,
                  },
                }"
              >
                <Sparkles :size="16" /> 用 AI 写文案
              </RouterLink>
              <template v-if="canEdit">
                <RouterLink class="btn btn--ghost btn--lg" :to="{ name: 'product-edit', params: { id: product.id } }">
                  <Edit3 :size="15" /> 编辑
                </RouterLink>
                <button
                  v-if="product.status === 'ON_SALE'"
                  type="button"
                  class="btn btn--ghost btn--lg"
                  :disabled="statusSaving"
                  @click="offShelf"
                >
                  <Archive :size="15" /> 下架
                </button>
              </template>
            </div>

            <p class="detail-hint">
              <template v-if="product.status === 'ON_SALE'">
                在售中 · 登录后可以留言、回复、收藏或申请购买
              </template>
              <template v-else-if="product.status === 'RESERVED'">
                已被买家申请购买，等待卖家确认
              </template>
              <template v-else-if="product.status === 'SOLD'">已售出</template>
              <template v-else>已下架</template>
            </p>
          </div>
        </div>

        <div v-if="createdOrder" class="order-created" role="status">
          <div>
            <strong>购买申请已提交</strong>
            <p>
              订单 {{ createdOrder.orderNo }} 已进入“待卖家确认”，商品现已为这笔订单预留。
            </p>
          </div>
          <div class="order-created__actions">
            <RouterLink
              class="btn btn--primary btn--sm"
              :to="{ name: 'order-detail', params: { id: createdOrder.id } }"
            >
              查看订单
            </RouterLink>
            <button type="button" class="btn btn--ghost btn--sm" @click="createdOrder = null">
              关闭
            </button>
          </div>
        </div>

        <form v-if="orderFormOpen" id="order-form" class="order-form" @submit.prevent="submitOrder">
          <div class="order-form__head">
            <div>
              <h2>申请购买</h2>
              <p>提交后商品会为这笔申请预留，等待卖家确认。面交信息可选填。</p>
            </div>
            <button
              type="button"
              class="btn btn--ghost btn--sm"
              :disabled="orderSubmitting"
              @click="cancelOrderForm"
            >
              取消
            </button>
          </div>

          <div class="order-form__grid">
            <label>
              <span>见面地点</span>
              <input
                v-model="orderForm.meetPlace"
                class="order-form__input"
                type="text"
                maxlength="200"
                placeholder="例如：东门快递站"
              />
            </label>
            <label>
              <span>见面时间</span>
              <input
                v-model="orderForm.meetTime"
                class="order-form__input"
                type="datetime-local"
              />
            </label>
            <label class="order-form__wide">
              <span>给卖家留言</span>
              <textarea
                v-model="orderForm.buyerNote"
                class="order-form__input"
                rows="3"
                maxlength="500"
                placeholder="可以说明想要的配件、交易方式等"
              ></textarea>
            </label>
          </div>

          <p v-if="orderError" class="message-error" role="alert">{{ orderError }}</p>
          <div class="order-form__actions">
            <button type="submit" class="btn btn--primary" :disabled="orderSubmitting">
              {{ orderSubmitting ? '提交中…' : '提交购买申请' }}
            </button>
            <span>提交后可在“我的购买”中查看进度。</span>
          </div>
        </form>

        <div class="detail-content-grid">
          <section class="detail-description">
            <h2>物品描述</h2>
            <p>{{ product.description }}</p>
          </section>

          <aside class="detail-seller">
            <div class="detail-seller__avatar">{{ initialOf(product.sellerNickname) }}</div>
            <div>
              <h3>{{ product.sellerNickname }}</h3>
              <p>商品发布者</p>
            </div>
            <RouterLink class="btn btn--ghost btn--sm" :to="{ name: 'market', query: { categoryId: product.categoryId } }">
              看看同类商品
            </RouterLink>
          </aside>
        </div>

        <section id="messages" class="detail-messages">
          <div class="section-heading">
            <div>
              <h2>留言 · {{ messageCount }}</h2>
              <p>询问成色、配件或交易方式，留下一条留言。</p>
            </div>
          </div>

          <div class="message-composer">
            <template v-if="auth.isAuthenticated">
              <div v-if="replyTarget" class="reply-target">
                <span>回复 <strong>{{ replyTarget.nickname }}</strong></span>
                <button type="button" aria-label="取消回复" @click="cancelReply"><X :size="13" /> 取消</button>
              </div>
              <label class="sr-only" for="message-content">留言内容</label>
              <textarea
                id="message-content"
                ref="messageInput"
                v-model="messageText"
                class="textarea"
                placeholder="问问成色、配件、交易地点，或者告诉卖家你也想要"
                maxlength="500"
              ></textarea>
              <div class="message-composer__footer">
                <span class="message-composer__count" :class="{ 'is-over': messageLength > 500 }">
                  {{ messageLength }} / 500
                </span>
                <button type="button" class="btn btn--primary btn--sm" :disabled="!canSendMessage" @click="sendMessage">
                  <Send :size="13" /> {{ messageSending ? '发送中…' : '发布留言' }}
                </button>
              </div>
              <p v-if="messageError" class="message-error">{{ messageError }}</p>
            </template>
            <div v-else class="message-login">
              <MessageCircle :size="18" />
              <p>登录后可以留言、回复与收藏。</p>
              <button type="button" class="btn btn--primary btn--sm" @click="goLogin">
                <LogIn :size="13" /> 登录后留言
              </button>
            </div>
          </div>

          <StatePanel
            v-if="messagesError"
            tone="error"
            title="留言暂时没有加载出来"
            :description="messagesError"
            action-label="重新加载"
            @action="loadMessages"
          />
          <MessageThread v-else-if="messages.roots.length" :tree="messages" @reply="chooseReply" />
          <div v-else class="message-empty">
            <MessageCircle :size="20" />
            <strong>还没有人留言</strong>
            <span>成为第一个留言的人。</span>
          </div>
        </section>
      </template>
    </div>
  </div>
</template>

<style scoped>
.product-detail {
  padding: 28px 0 64px;
}

.detail-crumb {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
  margin-bottom: 24px;
  color: var(--ink-faint);
  font-size: 12px;
}

.detail-crumb a {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--ink-soft);
  text-decoration: none;
}

.detail-crumb a:hover {
  color: var(--accent);
}

.detail-crumb__current {
  max-width: 360px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.detail-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 48px;
  align-items: start;
  padding-bottom: 40px;
  border-bottom: 1px solid var(--line);
}

.detail-media {
  aspect-ratio: 4 / 3;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface-muted);
}

.detail-info {
  min-width: 0;
  padding-top: 4px;
}

.detail-info__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.detail-owner {
  color: var(--ink-faint);
  font-size: 12px;
}

.detail-info h1 {
  margin: 18px 0 14px;
  font-size: clamp(26px, 3vw, 34px);
  font-weight: 600;
  line-height: 1.35;
  letter-spacing: -0.015em;
  overflow-wrap: anywhere;
}

.detail-price-row {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.detail-price {
  color: var(--ink);
  font-size: 28px;
  font-weight: 600;
}

.detail-original {
  color: var(--ink-faint);
  font-size: 13px;
}

.detail-facts {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
  margin: 26px 0 0;
  padding: 18px 0;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.detail-facts div {
  min-width: 0;
}

.detail-facts dt {
  margin-bottom: 5px;
  color: var(--ink-faint);
  font-size: 12px;
}

.detail-facts dd {
  display: flex;
  align-items: center;
  gap: 7px;
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.detail-avatar {
  display: inline-grid;
  place-items: center;
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  color: var(--ink);
  background: var(--surface-muted);
  font-size: 11px;
}

.detail-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 26px;
}

.detail-favorite {
  border-color: var(--line);
  background: var(--surface);
}

.detail-favorite--active {
  border-color: var(--accent);
  color: var(--accent);
}

.detail-favorite__count {
  color: var(--ink-faint);
  font-size: 12px;
}

.detail-hint {
  margin: 16px 0 0;
  color: var(--ink-faint);
  font-size: 12px;
}

.order-created {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  margin-top: 1rem;
  padding: 1rem;
  border: 1px solid color-mix(in srgb, var(--accent) 30%, var(--line));
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--accent) 7%, var(--surface));
}

.order-created strong {
  font-size: 0.95rem;
}

.order-created p {
  margin: 0.25rem 0 0;
  color: var(--ink-soft);
  font-size: 0.86rem;
  line-height: 1.65;
}

.order-created__actions {
  display: flex;
  gap: 0.5rem;
}

.order-form {
  margin-top: 1rem;
  padding: 1rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.order-form__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
}

.order-form__head h2 {
  margin: 0;
  font-size: 1.05rem;
}

.order-form__head p {
  margin: 0.3rem 0 0;
  color: var(--ink-soft);
  font-size: 0.84rem;
  line-height: 1.65;
}

.order-form__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
  margin-top: 0.9rem;
}

.order-form__grid label {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  color: var(--ink-soft);
  font-size: 0.82rem;
  font-weight: 600;
}

.order-form__wide {
  grid-column: 1 / -1;
}

.order-form__input {
  width: 100%;
  padding: 0.58rem 0.65rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--ink);
  font: inherit;
  font-size: 0.88rem;
  font-weight: 400;
}

.order-form__input:focus {
  border-color: var(--accent);
  outline: none;
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 16%, transparent);
}

.order-form__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
  margin-top: 0.85rem;
}

.order-form__actions span {
  color: var(--ink-faint);
  font-size: 0.78rem;
}

.detail-content-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 48px;
  padding: 36px 0;
  border-bottom: 1px solid var(--line);
}

.detail-description h2 {
  margin: 0 0 14px;
  font-size: 20px;
  font-weight: 600;
}

.detail-description p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.9;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.detail-seller {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr);
  gap: 10px 12px;
  align-items: center;
  align-content: start;
}

.detail-seller__avatar {
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  color: var(--ink);
  background: var(--surface-muted);
  font-size: 15px;
}

.detail-seller h3 {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
}

.detail-seller p {
  margin: 2px 0 0;
  color: var(--ink-faint);
  font-size: 12px;
}

.detail-seller .btn {
  grid-column: 1 / -1;
  justify-self: start;
  margin-top: 6px;
}

.detail-messages {
  padding-top: 36px;
}

.message-composer {
  padding: 18px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.message-composer .textarea {
  min-height: 104px;
}

.message-composer__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 10px;
}

.message-composer__count {
  color: var(--ink-faint);
  font-size: 12px;
}

.message-composer__count.is-over,
.message-error {
  color: var(--danger);
}

.message-error {
  margin: 10px 0 0;
  font-size: 12px;
}

.reply-target {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
  padding: 8px 10px;
  border-left: 2px solid var(--accent);
  color: var(--ink-soft);
  background: var(--bg);
  font-size: 12px;
}

.reply-target button {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  border: 0;
  color: var(--ink-faint);
  background: transparent;
  font-size: 12px;
  cursor: pointer;
}

.message-login {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  color: var(--ink-soft);
  font-size: 13px;
}

.message-login p {
  margin: 0 auto 0 0;
}

.message-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 38px 0;
  color: var(--ink-faint);
  font-size: 13px;
}

.message-empty strong {
  color: var(--ink-soft);
  font-size: 14px;
  font-weight: 500;
}

.message-empty svg {
  margin-bottom: 4px;
}

.detail-loading {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 48px;
}

.detail-loading__media {
  aspect-ratio: 4 / 3;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  background: var(--surface-muted);
  animation: detail-pulse 1.2s ease-in-out infinite;
}

.detail-loading__body {
  padding-top: 12px;
}

.detail-loading__line {
  height: 12px;
  margin-bottom: 14px;
  border-radius: 2px;
  background: var(--surface-muted);
  animation: detail-pulse 1.2s ease-in-out infinite;
}

.detail-loading__line--short {
  width: 30%;
}

.detail-loading__line--price {
  width: 42%;
  height: 22px;
}

@keyframes detail-pulse {
  50% {
    opacity: 0.55;
  }
}

@media (max-width: 900px) {
  .detail-hero,
  .detail-loading {
    grid-template-columns: 1fr;
    gap: 28px;
  }

  .detail-content-grid {
    grid-template-columns: 1fr;
    gap: 28px;
  }
}

@media (max-width: 640px) {
  .product-detail {
    padding-top: 20px;
  }

  .detail-hero {
    gap: 24px;
  }

  .detail-info__top {
    align-items: flex-start;
  }

  .detail-info h1 {
    font-size: 26px;
  }

  .detail-facts {
    grid-template-columns: 1fr;
    gap: 10px;
  }

  .detail-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .detail-actions .btn {
    width: 100%;
  }

  .order-form__grid {
    grid-template-columns: 1fr;
  }

  .order-form__head {
    flex-direction: column;
  }

  .order-created {
    align-items: flex-start;
  }

  .message-composer__footer {
    align-items: flex-end;
  }
}
</style>
