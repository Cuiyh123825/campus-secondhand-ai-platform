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
  Store,
  X,
} from 'lucide-vue-next'
import MessageThread from '@/components/MessageThread.vue'
import SmartImage from '@/components/SmartImage.vue'
import StatePanel from '@/components/StatePanel.vue'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import { marketApi } from '@/services/market'
import type { MessageTree, ProductDetail } from '@/types/api'
import type { MessageReplyTarget } from '@/types/ui'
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

const canManage = computed(() => {
  if (!product.value || !auth.user) {
    return false
  }
  return auth.user.id === product.value.userId || auth.isAdmin
})
const isOwner = computed(() => Boolean(product.value && auth.user?.id === product.value.userId))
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
    toast.push('已下架，你可以在「我的闲置」重新上架', 'success')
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

onMounted(loadProduct)
</script>

<template>
  <div class="product-detail-page">
    <div class="container">
      <nav class="detail-crumb" aria-label="面包屑">
        <RouterLink :to="{ name: 'home' }"><ArrowLeft :size="14" /> 首页</RouterLink>
        <span>/</span>
        <RouterLink :to="{ name: 'market' }">校园市集</RouterLink>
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
        :description="error || '可能已经下架或被删除，去市集看看其他闲置吧。'"
        action-label="回到校园市集"
        @action="router.push({ name: 'market' })"
      />

      <template v-else>
        <div class="detail-hero">
          <div class="detail-media">
            <SmartImage :src="product.coverImage" :alt="product.title" :seed="String(product.id)" />
            <span class="detail-media__label">CAMPUS FINDS / {{ product.categoryName || '未分类' }}</span>
          </div>

          <div class="detail-info">
            <div class="detail-info__top">
              <div class="detail-tags">
                <span class="condition-pill" :class="`condition-pill--${product.condition.toLowerCase()}`">
                  {{ conditionLabel(product.condition) }}
                </span>
                <span class="chip">{{ product.categoryName || '未分类' }}</span>
                <span v-if="product.status === 'OFF_SHELF'" class="chip">{{ statusLabel(product.status) }}</span>
              </div>
              <span v-if="isOwner" class="detail-owner-note">这是你发布的闲置</span>
            </div>

            <h1>{{ product.title }}</h1>

            <div class="detail-price-row">
              <strong class="detail-price">{{ formatPrice(product.price) }}</strong>
              <del v-if="product.originalPrice" class="detail-original">
                原价 {{ formatPrice(product.originalPrice) }}
              </del>
            </div>

            <div class="detail-facts">
              <div>
                <span>卖家</span>
                <strong><span class="detail-avatar">{{ initialOf(product.sellerNickname) }}</span>{{ product.sellerNickname }}</strong>
              </div>
              <div>
                <span>发布日期</span>
                <strong>{{ formatDateTime(product.createdAt) }}</strong>
              </div>
              <div>
                <span>最近更新</span>
                <strong>{{ formatDateTime(product.updatedAt) }}</strong>
              </div>
            </div>

            <div class="detail-actions">
              <button
                type="button"
                class="btn btn--lg detail-favorite"
                :class="{ 'detail-favorite--active': favorited }"
                :disabled="favoriteSaving"
                @click="toggleFavorite"
              >
                <Heart :size="18" :fill="favorited ? 'currentColor' : 'none'" />
                {{ favorited ? '已收藏' : '收藏' }}
                <span class="detail-favorite__count">{{ favoriteCount }}</span>
              </button>
              <a class="btn btn--primary btn--lg" href="#messages">
                <MessageCircle :size="17" /> 留言咨询
              </a>
              <template v-if="canManage">
                <RouterLink class="btn btn--ghost btn--lg" :to="{ name: 'product-edit', params: { id: product.id } }">
                  <Edit3 :size="16" /> 编辑
                </RouterLink>
                <button
                  v-if="product.status === 'ON_SALE'"
                  type="button"
                  class="btn btn--ghost btn--lg"
                  :disabled="statusSaving"
                  @click="offShelf"
                >
                  <Archive :size="16" /> 下架
                </button>
              </template>
            </div>

            <p v-if="product.status === 'ON_SALE'" class="detail-hint">
              <Store :size="14" /> 在售中 · 留言前请先登录，让卖家知道怎么联系你
            </p>
          </div>
        </div>

        <div class="detail-content-grid">
          <section class="detail-description card">
            <p class="eyebrow">ABOUT THIS FIND</p>
            <h2>物品描述</h2>
            <p>{{ product.description }}</p>
          </section>

          <aside class="detail-seller card">
            <div class="detail-seller__avatar">{{ initialOf(product.sellerNickname) }}</div>
            <div>
              <p class="eyebrow">SELLER</p>
              <h3>{{ product.sellerNickname }}</h3>
              <p class="detail-seller__note">校园闲置发布者</p>
            </div>
            <RouterLink class="btn btn--ghost btn--sm btn--block" :to="{ name: 'market', query: { categoryId: product.categoryId } }">
              看看 TA 的同类闲置
            </RouterLink>
          </aside>
        </div>

        <section id="messages" class="detail-messages">
          <div class="section-heading">
            <div>
              <p class="eyebrow">QUESTIONS & REPLIES</p>
              <h2>留言咨询 · {{ messageCount }}</h2>
              <p>想了解成色、配件或交易方式？留句话，让信息更透明。</p>
            </div>
          </div>

          <div class="message-composer card">
            <template v-if="auth.isAuthenticated">
              <div v-if="replyTarget" class="reply-target">
                <span>正在回复 <strong>{{ replyTarget.nickname }}</strong></span>
                <button type="button" aria-label="取消回复" @click="cancelReply"><X :size="14" /> 取消</button>
              </div>
              <label class="sr-only" for="message-content">留言内容</label>
              <textarea
                id="message-content"
                ref="messageInput"
                v-model="messageText"
                class="textarea"
                placeholder="问问成色、配件、交易地点，或者告诉卖家你也想要..."
                maxlength="500"
              ></textarea>
              <div class="message-composer__footer">
                <span class="message-composer__count" :class="{ 'is-over': messageLength > 500 }">
                  {{ messageLength }} / 500
                </span>
                <button type="button" class="btn btn--primary btn--sm" :disabled="!canSendMessage" @click="sendMessage">
                  <Send :size="14" /> {{ messageSending ? '发送中…' : '发布留言' }}
                </button>
              </div>
              <p v-if="messageError" class="field__error">{{ messageError }}</p>
            </template>
            <div v-else class="message-login">
              <MessageCircle :size="20" />
              <p>登录后可以留言、回复与收藏。</p>
              <button type="button" class="btn btn--primary btn--sm" @click="goLogin">
                <LogIn :size="14" /> 登录后留言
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
            <MessageCircle :size="22" />
            <strong>还没有人留言</strong>
            <span>成为第一个问问题的人，也许这件闲置正等着你。</span>
          </div>
        </section>
      </template>
    </div>
  </div>
</template>

<style scoped>
.product-detail-page {
  padding: 26px 0 50px;
}

.detail-crumb {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 25px;
  color: var(--ink-faint);
  font-size: 12px;
}

.detail-crumb a {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--ink-soft);
  text-decoration: none;
}

.detail-crumb a:hover {
  color: var(--green);
}

.detail-crumb__current {
  overflow: hidden;
  max-width: 420px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.detail-loading {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 38px;
}

.detail-loading__media,
.detail-loading__line {
  background: linear-gradient(90deg, #ede6d8 25%, #f8f4ea 50%, #ede6d8 75%);
  background-size: 200% 100%;
  animation: detail-shimmer 1.4s ease-in-out infinite;
}

.detail-loading__media {
  aspect-ratio: 4 / 3;
  border-radius: var(--radius-lg);
}

.detail-loading__body {
  padding: 24px 0;
}

.detail-loading__line {
  height: 16px;
  margin-bottom: 17px;
  border-radius: 999px;
}

.detail-loading__line--short {
  width: 34%;
  height: 11px;
}

.detail-loading__line--price {
  width: 46%;
  height: 34px;
  margin-top: 31px;
}

@keyframes detail-shimmer {
  to {
    background-position: -200% 0;
  }
}

.detail-hero {
  display: grid;
  grid-template-columns: 1fr 1fr;
  align-items: start;
  gap: 42px;
}

.detail-media {
  position: relative;
  aspect-ratio: 4 / 3;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
}

.detail-media__label {
  position: absolute;
  bottom: 16px;
  left: 16px;
  padding: 6px 11px;
  border: 1px solid rgba(255, 255, 255, 0.3);
  border-radius: 999px;
  color: #fffaf0;
  background: rgba(31, 43, 36, 0.45);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.detail-info {
  padding: 7px 0 0;
}

.detail-info__top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-bottom: 17px;
}

.detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.condition-pill {
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
}

.condition-pill--new {
  color: #1f5b3f;
  background: #dcece1;
}

.condition-pill--like_new {
  color: #5d4a13;
  background: #f1e8bc;
}

.condition-pill--good {
  color: #6b4a20;
  background: #f4e2cb;
}

.condition-pill--fair {
  color: #70443f;
  background: #f2dcd7;
}

.detail-owner-note {
  color: var(--amber-deep);
  font-size: 11px;
  font-weight: 700;
}

.detail-info h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: clamp(32px, 4.2vw, 52px);
  letter-spacing: -0.035em;
  line-height: 1.15;
}

.detail-price-row {
  display: flex;
  align-items: baseline;
  gap: 14px;
  margin: 20px 0 24px;
}

.detail-price {
  color: var(--green);
  font-family: var(--font-display);
  font-size: 44px;
  letter-spacing: -0.03em;
  line-height: 1;
}

.detail-original {
  color: var(--ink-faint);
  font-size: 13px;
}

.detail-facts {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px 20px;
  margin-bottom: 26px;
  padding: 19px 0;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.detail-facts div {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.detail-facts span {
  color: var(--ink-faint);
  font-size: 11px;
}

.detail-facts strong {
  display: flex;
  align-items: center;
  gap: 7px;
  color: var(--ink);
  font-size: 12px;
  font-weight: 600;
}

.detail-avatar {
  display: grid;
  place-items: center;
  width: 25px;
  height: 25px;
  border-radius: 50%;
  color: #f8f1e3;
  background: var(--green);
  font-size: 10px;
  font-weight: 700;
}

.detail-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 9px;
}

.detail-favorite {
  color: var(--green);
  background: var(--green-soft);
  border-color: transparent;
}

.detail-favorite--active {
  color: #fff8f1;
  background: var(--danger);
}

.detail-favorite__count {
  margin-left: 2px;
  font-size: 11px;
  opacity: 0.75;
}

.detail-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 18px 0 0;
  color: var(--ink-faint);
  font-size: 11px;
  line-height: 1.7;
}

.detail-content-grid {
  display: grid;
  grid-template-columns: 1.45fr 0.55fr;
  gap: 20px;
  margin-top: 43px;
}

.detail-description,
.detail-seller {
  padding: 27px;
}

.detail-description h2 {
  margin: 9px 0 16px;
  font-family: var(--font-display);
  font-size: 31px;
  letter-spacing: -0.02em;
}

.detail-description > p:last-child {
  margin: 0;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 2;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.detail-seller {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 13px;
}

.detail-seller__avatar {
  display: grid;
  place-items: center;
  width: 53px;
  height: 53px;
  border-radius: 50%;
  color: #f9f2e3;
  background: linear-gradient(145deg, #3e7c5f, #274a39);
  font-family: var(--font-display);
  font-size: 25px;
}

.detail-seller h3 {
  margin: 5px 0 2px;
  font-size: 18px;
}

.detail-seller__note {
  margin: 0;
  color: var(--ink-faint);
  font-size: 11px;
}

.detail-seller .btn {
  margin-top: 7px;
}

.detail-messages {
  margin-top: 54px;
}

.message-composer {
  margin-bottom: 22px;
  padding: 18px;
}

.message-composer .textarea {
  width: 100%;
}

.message-composer__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 11px;
}

.message-composer__count {
  color: var(--ink-faint);
  font-size: 11px;
}

.message-composer__count.is-over {
  color: var(--danger);
}

.reply-target {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
  padding: 7px 10px;
  border-radius: 9px;
  color: var(--amber-deep);
  background: var(--amber-soft);
  font-size: 11px;
}

.reply-target button {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  border: 0;
  color: inherit;
  background: transparent;
  font-size: 11px;
  cursor: pointer;
}

.message-login {
  display: flex;
  align-items: center;
  gap: 14px;
  color: var(--ink-soft);
}

.message-login p {
  flex: 1;
  margin: 0;
  font-size: 12px;
}

.message-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 42px 20px;
  border: 1px dashed var(--line);
  border-radius: var(--radius-md);
  color: var(--ink-faint);
  text-align: center;
}

.message-empty strong {
  color: var(--ink-soft);
  font-size: 14px;
}

.message-empty span {
  font-size: 12px;
}

@media (max-width: 900px) {
  .detail-hero,
  .detail-loading {
    grid-template-columns: 1fr;
    gap: 25px;
  }

  .detail-content-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .product-detail-page {
    padding-top: 17px;
  }

  .detail-info h1 {
    font-size: 36px;
  }

  .detail-price {
    font-size: 38px;
  }

  .detail-description,
  .detail-seller {
    padding: 21px;
  }

  .message-login {
    align-items: flex-start;
    flex-wrap: wrap;
  }
}
</style>
