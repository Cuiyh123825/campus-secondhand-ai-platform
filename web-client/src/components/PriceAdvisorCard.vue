<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Lightbulb, Sparkles } from 'lucide-vue-next'
import type { Condition, PriceAdviceResponse } from '@/types/api'
import { ApiError } from '@/services/http'
import { aiApi } from '@/services/ai'
import { conditionLabel, formatPrice } from '@/utils/format'

const props = defineProps<{
  categoryId: number | null
  condition: Condition
  title: string
  description: string
  purchasePrice: number | null
}>()

const emit = defineEmits<{
  apply: [price: number]
}>()

const submitting = ref(false)
const advice = ref<PriceAdviceResponse | null>(null)
const errorMessage = ref('')
const unauthorized = ref(false)
let requestVersion = 0

const scopeLabels: Record<string, string> = {
  SAME_CONDITION: '同分类同成色',
  CATEGORY: '同分类任意成色',
  ALL: '全站在售商品',
  FALLBACK: '按入手价与成色系数估算',
}

const canSubmit = computed(() => {
  return (
    props.categoryId != null &&
    props.categoryId > 0 &&
    props.title.trim().length > 0 &&
    props.description.trim().length > 0
  )
})

const missingHint = computed(() => {
  if (props.categoryId == null || props.categoryId <= 0) {
    return '请先选择分类。'
  }
  if (!props.title.trim() || !props.description.trim()) {
    return '请先填写标题和描述。'
  }
  return ''
})

const hasAnyPrice = computed(() => {
  return (
    advice.value != null &&
    (advice.value.low != null || advice.value.mid != null || advice.value.high != null)
  )
})

const basisText = computed(() => advice.value?.basis || '暂无说明')

function scopeLabel(value: string): string {
  return scopeLabels[value] || value
}

function confidenceLabel(value: number): string {
  if (!Number.isFinite(value)) {
    return String(value)
  }
  return value >= 0 && value <= 1 ? `${Math.round(value * 100)}%` : String(value)
}

watch(
  () => [props.categoryId, props.condition, props.title, props.description, props.purchasePrice] as const,
  () => {
    requestVersion += 1
    advice.value = null
    errorMessage.value = ''
    unauthorized.value = false
  },
)

async function requestAdvice(): Promise<void> {
  if (!canSubmit.value || submitting.value) {
    return
  }
  const version = requestVersion
  submitting.value = true
  errorMessage.value = ''
  unauthorized.value = false
  advice.value = null
  try {
    const result = await aiApi.priceAdvice({
      categoryId: props.categoryId as number,
      condition: props.condition,
      title: props.title.trim(),
      description: props.description.trim(),
      purchasePrice: props.purchasePrice,
    })
    if (version !== requestVersion) {
      return
    }
    advice.value = result
  } catch (error) {
    if (version !== requestVersion) {
      return
    }
    if (error instanceof ApiError) {
      if (error.status === 401) {
        unauthorized.value = true
        errorMessage.value = '登录状态已失效，请重新登录后再估价。'
      } else if (error.status === 429) {
        errorMessage.value = '估价请求过于频繁，请稍后再试。'
      } else {
        errorMessage.value = error.message
      }
    } else {
      errorMessage.value = 'AI 估价服务暂时不可用，请稍后再试。'
    }
  } finally {
    submitting.value = false
  }
}

function applyPrice(price: number | null): void {
  if (price == null) {
    return
  }
  emit('apply', price)
}
</script>

<template>
  <section class="price-advisor" aria-labelledby="price-advisor-title">
    <div class="price-advisor__heading">
      <div>
        <p class="price-advisor__eyebrow">
          <Sparkles :size="14" aria-hidden="true" />
          AI 辅助定价
        </p>
        <h2 id="price-advisor-title">先看看合理价格区间</h2>
      </div>
      <button
        type="button"
        class="btn btn--primary"
        :disabled="!canSubmit || submitting"
        @click="requestAdvice"
      >
        {{ submitting ? '估价中…' : '获取 AI 估价' }}
      </button>
    </div>

    <p class="price-advisor__hint">
      参考当前分类、成色和描述；原价（入手价）为选填，填写后可作为样本不足时的估算依据。结果只供定价，不会自动保存。
    </p>
    <p v-if="missingHint" class="price-advisor__hint price-advisor__hint--required">
      {{ missingHint }}
    </p>

    <p v-if="errorMessage" class="price-advisor__error" role="alert">
      {{ errorMessage }}
      <RouterLink v-if="unauthorized" class="price-advisor__login" to="/login">
        去登录
      </RouterLink>
    </p>

    <div v-if="advice" class="price-advisor__result">
      <div class="price-advisor__prices">
        <div>
          <span>偏低</span>
          <strong>{{ formatPrice(advice.low) }}</strong>
        </div>
        <div class="price-advisor__price--mid">
          <span>中间价</span>
          <strong>{{ formatPrice(advice.mid) }}</strong>
        </div>
        <div>
          <span>偏高</span>
          <strong>{{ formatPrice(advice.high) }}</strong>
        </div>
      </div>

      <div class="price-advisor__meta">
        <span>样本数 {{ advice.sampleCount }}</span>
        <span>范围 {{ scopeLabel(advice.scope) }}</span>
        <span>置信度 {{ confidenceLabel(advice.confidence) }}</span>
        <span v-if="advice.degraded" class="price-advisor__degraded">参考信息有限</span>
      </div>

      <p v-if="advice.fallbackReason" class="price-advisor__fallback">
        降级原因：{{ advice.fallbackReason }}
      </p>

      <p class="price-advisor__basis">
        <Lightbulb :size="15" aria-hidden="true" />
        依据：{{ basisText }}
      </p>
      <p class="price-advisor__explanation">{{ advice.explanation }}</p>

      <template v-if="hasAnyPrice">
        <div class="price-advisor__apply">
          <button
            type="button"
            class="btn btn--primary"
            :disabled="advice.mid == null"
            @click="applyPrice(advice.mid)"
          >
            采用中间价 {{ formatPrice(advice.mid) }}
          </button>
          <button
            type="button"
            class="btn btn--ghost"
            :disabled="advice.high == null"
            @click="applyPrice(advice.high)"
          >
            采用较高价 {{ formatPrice(advice.high) }}
          </button>
        </div>
        <p class="price-advisor__hint">
          采用后会填入现价字段，仍需点击保存才会生效。
        </p>
      </template>
      <p v-else class="price-advisor__fallback">
        暂无可采用的参考价，请补充商品信息或入手价后再试。
      </p>
    </div>

    <p v-else-if="!errorMessage" class="price-advisor__empty">
      当前成色：{{ conditionLabel(condition) }}。填写分类、标题和描述后获取估价。
    </p>
  </section>
</template>

<style scoped>
.price-advisor {
  padding: 1.15rem 1.2rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  background: color-mix(in srgb, var(--accent-soft) 55%, var(--surface));
}

.price-advisor__heading {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.8rem;
}

.price-advisor__eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  margin: 0 0 0.25rem;
  color: var(--accent-strong);
  font-size: 0.78rem;
  font-weight: 800;
  letter-spacing: 0.04em;
}

.price-advisor__heading h2 {
  margin: 0;
  font-size: 1.02rem;
}

.price-advisor__hint {
  margin: 0.7rem 0 0;
  color: var(--ink-soft);
  font-size: 0.84rem;
  line-height: 1.65;
}

.price-advisor__hint--required {
  color: var(--warning);
}

.price-advisor__error {
  margin: 0.75rem 0 0;
  padding: 0.65rem 0.75rem;
  border: 1px solid color-mix(in srgb, var(--danger) 30%, var(--line));
  border-radius: var(--radius-sm);
  background: var(--danger-soft);
  color: var(--danger);
  font-size: 0.86rem;
}

.price-advisor__login {
  margin-left: 0.35rem;
  font-weight: 700;
  text-decoration: underline;
}

.price-advisor__result {
  margin-top: 0.9rem;
  padding-top: 0.9rem;
  border-top: 1px dashed var(--line);
}

.price-advisor__prices {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.6rem;
}

.price-advisor__prices div {
  padding: 0.75rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.price-advisor__prices span {
  display: block;
  color: var(--ink-soft);
  font-size: 0.75rem;
}

.price-advisor__prices strong {
  display: block;
  margin-top: 0.2rem;
  font-size: 1.1rem;
}

.price-advisor__price--mid {
  border-color: color-mix(in srgb, var(--accent) 40%, var(--line)) !important;
  background: var(--accent-soft) !important;
}

.price-advisor__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem 1rem;
  margin-top: 0.75rem;
  color: var(--ink-soft);
  font-size: 0.8rem;
}

.price-advisor__degraded {
  color: var(--warning);
  font-weight: 700;
}

.price-advisor__fallback {
  margin: 0.55rem 0 0;
  color: var(--warning);
  font-size: 0.84rem;
  line-height: 1.6;
}

.price-advisor__basis {
  display: flex;
  align-items: flex-start;
  gap: 0.35rem;
  margin: 0.75rem 0 0;
  color: var(--ink-soft);
  font-size: 0.84rem;
  line-height: 1.65;
}

.price-advisor__explanation {
  margin: 0.35rem 0 0;
  color: var(--ink);
  font-size: 0.9rem;
  line-height: 1.7;
  white-space: pre-wrap;
}

.price-advisor__apply {
  display: flex;
  flex-wrap: wrap;
  gap: 0.55rem;
  margin-top: 0.85rem;
}

.price-advisor__empty {
  margin: 0.8rem 0 0;
  color: var(--ink-faint);
  font-size: 0.84rem;
}

@media (max-width: 560px) {
  .price-advisor__prices {
    grid-template-columns: 1fr;
  }
}
</style>
