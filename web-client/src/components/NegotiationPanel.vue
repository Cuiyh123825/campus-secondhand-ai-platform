<script setup lang="ts">
import { computed, ref } from 'vue'
import { Copy, Sparkles, X } from 'lucide-vue-next'
import type { NegotiationAction, NegotiationResponse, ProductSummary } from '@/types/api'
import { aiApi } from '@/services/ai'
import { ApiError } from '@/services/http'
import { useToastStore } from '@/stores/toast'
import { formatPrice } from '@/utils/format'

const props = defineProps<{
  product: ProductSummary
}>()

const emit = defineEmits<{
  close: []
}>()

const toast = useToastStore()
const listingPrice = props.product.price
const offer = ref<number | null>(listingPrice)
const buyerMessage = ref('')
const submitting = ref(false)
const result = ref<NegotiationResponse | null>(null)
const errorMessage = ref('')

const actionLabels: Record<NegotiationAction, string> = {
  ACCEPT: '可以接受',
  COUNTER: '建议还价',
  WALK_AWAY: '不建议成交',
}

const scopeLabels: Record<string, string> = {
  SAME_CONDITION: '同分类同成色',
  CATEGORY: '同分类任意成色',
  ALL: '全站在售商品',
  FALLBACK: '按挂牌价与成色估算',
}

const canSubmit = computed(() => {
  return !submitting.value && typeof offer.value === 'number' && Number.isFinite(offer.value) && offer.value > 0
})

function actionLabel(action: NegotiationAction): string {
  return actionLabels[action] || action
}

function confidenceLabel(value: number): string {
  if (!Number.isFinite(value)) {
    return String(value)
  }
  return value >= 0 && value <= 1 ? `${Math.round(value * 100)}%` : String(value)
}

function scopeLabel(value: string): string {
  return scopeLabels[value] || value
}

async function submit(): Promise<void> {
  if (!canSubmit.value) {
    return
  }
  submitting.value = true
  errorMessage.value = ''
  result.value = null
  try {
    result.value = await aiApi.negotiate({
      productId: props.product.id,
      offer: offer.value as number,
      buyerMessage: buyerMessage.value.trim() || undefined,
    })
  } catch (error) {
    if (error instanceof ApiError) {
      if (error.status === 401) {
        errorMessage.value = '登录状态已失效，请重新登录后再试。'
      } else if (error.status === 429) {
        errorMessage.value = '议价请求过于频繁，请稍后再试。'
      } else {
        errorMessage.value = error.message
      }
    } else {
      errorMessage.value = 'AI 议价服务暂时不可用，请稍后再试。'
    }
  } finally {
    submitting.value = false
  }
}

async function copyReply(): Promise<void> {
  const message = result.value?.message
  if (!message) {
    return
  }
  try {
    await navigator.clipboard.writeText(message)
    toast.push('回复已复制，可手动发送给买家', 'success')
  } catch {
    toast.push('复制失败，请手动选择回复内容', 'error')
  }
}
</script>

<template>
  <div class="negotiation-overlay" @click.self="emit('close')">
    <section
      class="negotiation"
      role="dialog"
      aria-modal="true"
      aria-labelledby="negotiation-title"
    >
      <header class="negotiation__head">
        <div>
          <p class="negotiation__eyebrow">
            <Sparkles :size="14" aria-hidden="true" />
            卖家议价助手
          </p>
          <h2 id="negotiation-title">{{ product.title }}</h2>
          <p class="negotiation__subtitle">挂牌价 {{ formatPrice(listingPrice) }}</p>
        </div>
        <button type="button" class="negotiation__close" aria-label="关闭议价助手" @click="emit('close')">
          <X :size="18" />
        </button>
      </header>

      <p class="negotiation__hint">
        给出买家出价和一句买家留言，AI 会根据在售商品行情给出是否接受、还价或放弃的建议。结果只供卖家参考，不会自动发送给买家。
      </p>

      <form class="negotiation__form" @submit.prevent="submit">
        <label class="negotiation__field">
          <span>买家出价（元）</span>
          <input
            v-model.number="offer"
            type="number"
            min="0.01"
            step="0.01"
            inputmode="decimal"
            placeholder="例如 540"
          />
        </label>
        <label class="negotiation__field">
          <span>买家留言（选填）</span>
          <input
            v-model="buyerMessage"
            type="text"
            maxlength="200"
            placeholder="例如：同学，能少一点吗？"
          />
        </label>
        <button type="submit" class="btn btn--primary" :disabled="!canSubmit">
          {{ submitting ? '分析中…' : '生成议价建议' }}
        </button>
      </form>

      <p v-if="errorMessage" class="negotiation__error" role="alert">{{ errorMessage }}</p>

      <div v-if="result" class="negotiation__result" aria-live="polite">
        <div class="negotiation__result-head">
          <span class="negotiation__action" :class="`negotiation__action--${result.action.toLowerCase()}`">
            {{ actionLabel(result.action) }}
          </span>
          <span class="negotiation__meta">
            {{ scopeLabel(result.scope) }} · 样本 {{ result.sampleCount }} · 置信度
            {{ confidenceLabel(result.confidence) }}
          </span>
        </div>

        <dl class="negotiation__prices">
          <div>
            <dt>挂牌价</dt>
            <dd>{{ formatPrice(result.listingPrice) }}</dd>
          </div>
          <div>
            <dt>买家出价</dt>
            <dd>{{ formatPrice(result.offer) }}</dd>
          </div>
          <div>
            <dt>可接受底线</dt>
            <dd>{{ formatPrice(result.floorPrice) }}</dd>
          </div>
          <div>
            <dt>建议目标价</dt>
            <dd>{{ formatPrice(result.targetPrice) }}</dd>
          </div>
          <div v-if="result.counterPrice != null">
            <dt>建议还价</dt>
            <dd>{{ formatPrice(result.counterPrice) }}</dd>
          </div>
        </dl>

        <div class="negotiation__message">
          <p>{{ result.message }}</p>
          <button type="button" class="btn btn--ghost btn--sm" @click="copyReply">
            <Copy :size="13" /> 复制回复
          </button>
        </div>

        <p v-if="result.degraded" class="negotiation__meta">
          参考信息有限<template v-if="result.fallbackReason">：{{ result.fallbackReason }}</template>
        </p>
      </div>
    </section>
  </div>
</template>

<style scoped>
.negotiation-overlay {
  position: fixed;
  inset: 0;
  z-index: 80;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: rgba(20, 28, 24, 0.42);
}

.negotiation {
  width: min(560px, 100%);
  max-height: calc(100vh - 48px);
  overflow-y: auto;
  padding: 26px;
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  background: var(--surface);
  box-shadow: 0 24px 60px rgba(20, 28, 24, 0.2);
}

.negotiation__head {
  display: flex;
  justify-content: space-between;
  gap: 20px;
}

.negotiation__eyebrow {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0 0 6px;
  color: var(--accent);
  font-size: 12px;
  font-weight: 600;
}

.negotiation__head h2 {
  margin: 0 0 4px;
  font-size: 20px;
  font-weight: 600;
  line-height: 1.4;
}

.negotiation__subtitle,
.negotiation__hint,
.negotiation__meta {
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.7;
}

.negotiation__subtitle {
  margin: 0;
}

.negotiation__hint {
  margin: 16px 0;
}

.negotiation__close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  flex: 0 0 auto;
  border: 0;
  border-radius: var(--radius-sm);
  color: var(--ink-soft);
  background: transparent;
  cursor: pointer;
}

.negotiation__close:hover {
  color: var(--ink);
  background: var(--surface-muted);
}

.negotiation__form {
  display: grid;
  gap: 12px;
}

.negotiation__field {
  display: grid;
  gap: 6px;
  color: var(--ink-soft);
  font-size: 12px;
}

.negotiation__field input {
  width: 100%;
  box-sizing: border-box;
  padding: 9px 11px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  color: var(--ink);
  background: var(--surface);
  font-size: 14px;
}

.negotiation__field input:focus {
  outline: 2px solid var(--accent-soft);
  border-color: var(--accent);
}

.negotiation__error {
  margin: 12px 0 0;
  color: var(--danger);
  font-size: 12px;
  line-height: 1.7;
}

.negotiation__result {
  margin-top: 20px;
  padding-top: 18px;
  border-top: 1px solid var(--line-soft);
}

.negotiation__result-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.negotiation__action {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
}

.negotiation__action--accept {
  color: var(--accent-strong);
  background: var(--accent-soft);
}

.negotiation__action--counter {
  color: var(--warning);
  background: var(--warning-soft);
}

.negotiation__action--walk_away {
  color: var(--danger);
  background: var(--danger-soft);
}

.negotiation__prices {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
  gap: 10px;
  margin: 16px 0;
}

.negotiation__prices div {
  padding: 10px;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-sm);
  background: var(--surface-muted);
}

.negotiation__prices dt {
  color: var(--ink-faint);
  font-size: 11px;
}

.negotiation__prices dd {
  margin: 4px 0 0;
  font-size: 15px;
  font-weight: 600;
}

.negotiation__message {
  padding: 14px;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  background: var(--surface-muted);
}

.negotiation__message p {
  margin: 0 0 10px;
  font-size: 14px;
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
}

@media (max-width: 640px) {
  .negotiation-overlay {
    padding: 12px;
  }

  .negotiation {
    padding: 20px;
  }
}
</style>
