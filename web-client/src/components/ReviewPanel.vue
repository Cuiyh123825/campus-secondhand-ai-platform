<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RefreshCw, Star } from 'lucide-vue-next'
import { reviewApi } from '@/services/review'
import { ApiError } from '@/services/http'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import type { CreditSummary, ReviewItem } from '@/types/api'
import { formatDateTime } from '@/utils/format'

const props = defineProps<{
  orderId: number
  buyerId: number
  sellerId: number
  status: string
}>()

const auth = useAuthStore()
const toast = useToastStore()

const reviews = ref<ReviewItem[]>([])
const credit = ref<CreditSummary | null>(null)
const loading = ref(false)
const loadError = ref('')
const rating = ref(5)
const content = ref('')
const submitting = ref(false)
const submitError = ref('')

const isParticipant = computed(() => {
  const userId = auth.user?.id
  return Boolean(userId && (userId === props.buyerId || userId === props.sellerId))
})
const counterpartId = computed(() => {
  const userId = auth.user?.id
  if (!userId) {
    return null
  }
  return userId === props.buyerId ? props.sellerId : props.buyerId
})
const completed = computed(() => props.status === 'COMPLETED')
const myReview = computed(() => reviews.value.find((item) => item.reviewerId === auth.user?.id))
const canReview = computed(() => isParticipant.value && completed.value && !myReview.value)

function errorText(error: unknown, fallback: string): string {
  return error instanceof ApiError ? error.message : fallback
}

async function loadReviews(): Promise<void> {
  if (!isParticipant.value) {
    reviews.value = []
    return
  }
  loading.value = true
  loadError.value = ''
  try {
    reviews.value = await reviewApi.listReviews(props.orderId)
  } catch (error) {
    loadError.value = errorText(error, '评价加载失败，请稍后再试。')
  } finally {
    loading.value = false
  }
}

async function loadCredit(): Promise<void> {
  if (!counterpartId.value) {
    credit.value = null
    return
  }
  try {
    credit.value = await reviewApi.getCredit(counterpartId.value)
  } catch {
    credit.value = null
  }
}

async function submitReview(): Promise<void> {
  if (!canReview.value || submitting.value) {
    return
  }
  if (rating.value < 1 || rating.value > 5) {
    submitError.value = '请选择 1 到 5 星评分。'
    return
  }
  if (content.value.trim().length > 500) {
    submitError.value = '评价内容不能超过 500 个字。'
    return
  }
  submitting.value = true
  submitError.value = ''
  try {
    const created = await reviewApi.createReview(props.orderId, {
      rating: rating.value,
      content: content.value.trim() || null,
    })
    reviews.value = [...reviews.value, created]
    content.value = ''
    rating.value = 5
    toast.push('评价已提交，感谢你的反馈。', 'success')
    await loadCredit()
  } catch (error) {
    submitError.value = errorText(error, '评价提交失败，请稍后再试。')
    if (error instanceof ApiError && error.status === 409) {
      await loadReviews()
    }
  } finally {
    submitting.value = false
  }
}

watch(
  [() => props.orderId, () => auth.user?.id],
  () => {
    void loadReviews()
    void loadCredit()
  },
  { immediate: true },
)

watch(
  () => props.status,
  (status) => {
    if (status === 'COMPLETED') {
      void loadReviews()
    }
  },
)
</script>

<template>
  <section v-if="isParticipant" class="review-panel">
    <div class="review-panel__head">
      <div>
        <h2><Star :size="18" /> 交易评价</h2>
        <p class="review-panel__hint">只有交易完成的订单可以评价，每位参与者每单可评价一次。</p>
      </div>
      <button
        type="button"
        class="review-panel__refresh"
        :disabled="loading"
        aria-label="刷新评价"
        @click="loadReviews"
      >
        <RefreshCw :size="14" :class="{ 'review-panel__spin': loading }" />
      </button>
    </div>

    <p v-if="credit" class="review-panel__credit">
      对方信用
      <strong>{{ credit.averageRating.toFixed(1) }}</strong> / 5
      <span>· {{ credit.reviewCount }} 条评价</span>
      <span v-if="credit.reviewCount">· 好评率 {{ credit.positiveRate }}%</span>
      <span>· 已完成 {{ credit.completedOrderCount }} 单</span>
    </p>

    <p v-if="loadError" class="review-panel__error" role="alert">
      {{ loadError }}
      <button type="button" class="review-panel__link" @click="loadReviews">重新加载</button>
    </p>

    <div v-if="reviews.length" class="review-list">
      <article v-for="review in reviews" :key="review.id" class="review-item">
        <header class="review-item__head">
          <strong>{{ review.reviewerNickname }}</strong>
          <span class="review-item__role">
            {{ review.reviewerRole === 'BUYER' ? '买家' : '卖家' }}
          </span>
          <span class="review-item__stars" :aria-label="`${review.rating} 星评价`">
            <Star v-for="n in 5" :key="n" :size="13" :fill="n <= review.rating ? 'currentColor' : 'none'" />
          </span>
          <time>{{ formatDateTime(review.createdAt) }}</time>
        </header>
        <p class="review-item__content">{{ review.content || '未填写文字评价' }}</p>
      </article>
    </div>
    <p v-else-if="!loading && !loadError" class="review-panel__empty">还没有评价。</p>

    <p v-if="!completed" class="review-panel__empty">订单完成后，买卖双方可以互相评价。</p>
    <p v-else-if="myReview" class="review-panel__done">你已完成评价，感谢你的反馈。</p>

    <form v-if="canReview" class="review-form" @submit.prevent="submitReview">
      <fieldset class="review-form__rating">
        <legend>给对方的评分</legend>
        <div class="review-stars" role="radiogroup" aria-label="评分">
          <button
            v-for="n in 5"
            :key="n"
            type="button"
            class="review-star"
            :class="{ 'review-star--active': n <= rating }"
            role="radio"
            :aria-checked="rating === n"
            :aria-label="`${n} 星`"
            @click="rating = n"
          >
            <Star :size="20" :fill="n <= rating ? 'currentColor' : 'none'" />
          </button>
        </div>
        <span class="review-form__value">{{ rating }} 星</span>
      </fieldset>
      <label for="review-content">评价内容（选填）</label>
      <textarea
        id="review-content"
        v-model="content"
        rows="3"
        maxlength="500"
        placeholder="描述一下这次交易体验，帮助其他同学了解对方"
      ></textarea>
      <div class="review-form__foot">
        <span>{{ content.length }} / 500</span>
        <span v-if="submitError" class="review-panel__error" role="alert">{{ submitError }}</span>
        <button type="submit" class="review-form__submit" :disabled="submitting">
          {{ submitting ? '提交中…' : '提交评价' }}
        </button>
      </div>
    </form>
  </section>
</template>

<style scoped>
.review-panel {
  margin-top: 1rem;
  padding: 1rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.review-panel__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.75rem;
}

.review-panel__head h2 {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  margin: 0;
  font-size: 1rem;
}

.review-panel__hint {
  margin: 0.35rem 0 0;
  color: var(--ink-soft);
  font-size: 0.8rem;
  line-height: 1.6;
}

.review-panel__refresh {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 2rem;
  height: 2rem;
  border: 1px solid var(--line);
  border-radius: 50%;
  background: var(--surface);
  color: var(--ink-soft);
  cursor: pointer;
}

.review-panel__spin {
  animation: review-spin 1s linear infinite;
}

@keyframes review-spin {
  to {
    transform: rotate(360deg);
  }
}

.review-panel__credit {
  margin: 0.75rem 0 0;
  padding: 0.55rem 0.7rem;
  border-radius: var(--radius-sm);
  background: color-mix(in srgb, var(--accent) 9%, var(--surface));
  color: var(--ink-soft);
  font-size: 0.82rem;
  line-height: 1.6;
}

.review-panel__credit strong {
  color: var(--accent-strong);
}

.review-panel__credit span {
  margin-left: 0.35rem;
}

.review-panel__empty,
.review-panel__done {
  margin: 0.75rem 0 0;
  color: var(--ink-soft);
  font-size: 0.85rem;
  line-height: 1.7;
}

.review-panel__done {
  color: var(--accent-strong);
}

.review-panel__error {
  margin: 0.6rem 0 0;
  color: var(--danger);
  font-size: 0.8rem;
  line-height: 1.6;
}

.review-panel__link {
  margin-left: 0.35rem;
  border: 0;
  padding: 0;
  background: transparent;
  color: var(--accent-strong);
  font: inherit;
  text-decoration: underline;
  cursor: pointer;
}

.review-list {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  margin-top: 0.75rem;
}

.review-item {
  padding: 0.65rem 0.75rem;
  border-radius: var(--radius-sm);
  background: var(--surface-muted);
}

.review-item__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.4rem;
  color: var(--ink-faint);
  font-size: 0.76rem;
}

.review-item__head strong {
  color: var(--ink);
  font-size: 0.84rem;
}

.review-item__role {
  padding: 0.05rem 0.35rem;
  border-radius: 999px;
  background: var(--surface);
  font-size: 0.7rem;
}

.review-item__stars {
  display: inline-flex;
  color: var(--warning);
}

.review-item__head time {
  margin-left: auto;
  white-space: nowrap;
}

.review-item__content {
  margin: 0.35rem 0 0;
  color: var(--ink-soft);
  font-size: 0.84rem;
  line-height: 1.65;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.review-form {
  margin-top: 0.9rem;
  padding-top: 0.9rem;
  border-top: 1px solid var(--line);
}

.review-form__rating {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  margin: 0 0 0.7rem;
  padding: 0;
  border: 0;
}

.review-form__rating legend,
.review-form label {
  width: 100%;
  margin-bottom: 0.2rem;
  padding: 0;
  color: var(--ink-soft);
  font-size: 0.8rem;
  font-weight: 600;
}

.review-form label {
  display: block;
  margin-bottom: 0.35rem;
}

.review-stars {
  display: inline-flex;
  gap: 0.15rem;
}

.review-star {
  border: 0;
  padding: 0.1rem;
  background: transparent;
  color: var(--ink-faint);
  cursor: pointer;
}

.review-star--active {
  color: var(--warning);
}

.review-form__value {
  color: var(--ink-faint);
  font-size: 0.78rem;
}

.review-form textarea {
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

.review-form textarea:focus {
  border-color: var(--accent);
  outline: none;
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 16%, transparent);
}

.review-form__foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-top: 0.5rem;
  color: var(--ink-faint);
  font-size: 0.76rem;
}

.review-form__submit {
  padding: 0.45rem 0.8rem;
  border: 1px solid var(--accent);
  border-radius: var(--radius-sm);
  background: var(--accent);
  color: #fff;
  font: inherit;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
}

.review-form__submit:disabled {
  cursor: wait;
  opacity: 0.65;
}
</style>
