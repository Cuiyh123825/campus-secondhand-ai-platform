<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowRight,
  Clipboard,
  Copy,
  Loader2,
  RotateCcw,
} from 'lucide-vue-next'
import ServiceStatus from '@/components/ServiceStatus.vue'
import { useToastStore } from '@/stores/toast'
import { aiApi } from '@/services/ai'
import { marketApi } from '@/services/market'
import type { Category, Condition, CopywritingResponse } from '@/types/api'
import { formatPrice } from '@/utils/format'
import { CONDITION_OPTIONS } from '@/utils/format'
import {
  validateCopywritingForm,
  type CopywritingFormValues,
  type FormErrors,
} from '@/utils/validation'

const route = useRoute()
const router = useRouter()
const toast = useToastStore()

const categories = ref<Category[]>([])
const categoryError = ref('')
const generating = ref(false)
const error = ref('')
const result = ref<CopywritingResponse | null>(null)
const errors = reactive<FormErrors>({})

const form = reactive<{
  name: string
  condition: Condition
  purchasePrice: string
  categoryId: number
  keywords: string
}>({
  name: '',
  condition: 'GOOD',
  purchasePrice: '',
  categoryId: 0,
  keywords: '',
})

const priceRange = computed(() =>
  result.value
    ? `${formatPrice(result.value.suggestedPriceMin)} - ${formatPrice(result.value.suggestedPriceMax)}`
    : '',
)
const applyPrice = computed(() =>
  result.value ? ((result.value.suggestedPriceMin + result.value.suggestedPriceMax) / 2).toFixed(2) : '',
)

const examples = [
  { name: '山地自行车', condition: 'LIKE_NEW' as Condition, purchasePrice: '1200', keywords: '校园代步，车况好，送车锁' },
  { name: '宿舍台灯', condition: 'GOOD' as Condition, purchasePrice: '89', keywords: '护眼，可调亮度，毕业出' },
  { name: '考研英语资料', condition: 'LIKE_NEW' as Condition, purchasePrice: '68', keywords: '几乎没写，含真题' },
]

function messageOf(value: unknown, fallback: string): string {
  return value instanceof Error ? value.message : fallback
}

function clearError(field: keyof CopywritingFormValues): void {
  delete errors[field]
}

function queryText(value: unknown): string {
  return typeof value === 'string' ? value : ''
}

function applyQueryPrefill(): void {
  const name = queryText(route.query.name).trim() || queryText(route.query.title).trim()
  if (name) {
    form.name = name.slice(0, 100)
  }
  const condition = queryText(route.query.condition)
  if (CONDITION_OPTIONS.some((option) => option.value === condition)) {
    form.condition = condition as Condition
  }
  const purchasePrice = queryText(route.query.purchasePrice).trim()
  if (purchasePrice && Number.isFinite(Number(purchasePrice)) && Number(purchasePrice) > 0) {
    form.purchasePrice = purchasePrice
  }
  const categoryId = Number(queryText(route.query.categoryId))
  if (Number.isInteger(categoryId) && categoryId > 0 && categories.value.some((item) => item.id === categoryId)) {
    form.categoryId = categoryId
  }
  const keywords = queryText(route.query.keywords).trim()
  if (keywords) {
    form.keywords = keywords.slice(0, 200)
  }
}

function useExample(example: (typeof examples)[number]): void {
  form.name = example.name
  form.condition = example.condition
  form.purchasePrice = example.purchasePrice
  form.keywords = example.keywords
  Object.keys(errors).forEach((key) => delete errors[key])
  error.value = ''
}

async function loadCategories(): Promise<void> {
  categoryError.value = ''
  try {
    categories.value = await marketApi.getCategories()
  } catch (caught) {
    categoryError.value = messageOf(caught, '分类暂时没有加载出来')
  }
}

async function generate(): Promise<void> {
  error.value = ''
  Object.keys(errors).forEach((key) => delete errors[key])
  const candidate: CopywritingFormValues = { ...form, categoryId: form.categoryId || null }
  const found = validateCopywritingForm(candidate)
  Object.assign(errors, found)
  if (Object.keys(found).length) {
    return
  }

  generating.value = true
  result.value = null
  try {
    result.value = await aiApi.generateCopywriting({
      name: form.name.trim(),
      condition: form.condition,
      purchasePrice: Number(form.purchasePrice),
      categoryId: form.categoryId || null,
      keywords: form.keywords.trim() || null,
    })
  } catch (caught) {
    error.value = messageOf(caught, 'AI 助手暂时没有响应，请稍后再试')
  } finally {
    generating.value = false
  }
}

async function copyText(text: string, label: string): Promise<void> {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text)
    } else {
      const textarea = document.createElement('textarea')
      textarea.value = text
      textarea.style.position = 'fixed'
      textarea.style.opacity = '0'
      textarea.style.left = '-9999px'
      document.body.appendChild(textarea)
      textarea.select()
      const copied = document.execCommand('copy')
      document.body.removeChild(textarea)
      if (!copied) {
        throw new Error('copy failed')
      }
    }
    toast.push(`${label}已复制`, 'success')
  } catch {
    toast.push('复制没有成功，请手动选择文字复制', 'error')
  }
}

async function applyToPublish(): Promise<void> {
  if (!result.value) {
    return
  }
  await router.push({
    name: 'product-new',
    query: {
      title: result.value.title,
      description: result.value.description,
      categoryId: form.categoryId || undefined,
      condition: form.condition,
      price: applyPrice.value,
    },
  })
}

function resetResult(): void {
  result.value = null
  error.value = ''
}

onMounted(async () => {
  await loadCategories()
  applyQueryPrefill()
})
</script>

<template>
  <div class="copy-page">
    <div class="container">
      <header class="copy-head">
        <h1>AI 商品文案</h1>
        <p class="copy-head__lead">
          输入物品名称、成色和入手价，结合同类商品价格生成标题、描述和参考价建议。生成结果请核对后再发布。
        </p>
        <div class="copy-head__meta">
          <ServiceStatus />
          <span class="copy-head__note">DeepSeek 生成，结果仅作参考</span>
        </div>
      </header>

      <div class="copy-layout">
        <section class="copy-column">
          <div class="copy-column__head">
            <h2>商品信息</h2>
            <p>最少填写物品名称和入手价。</p>
          </div>

          <form class="copy-panel copy-form" novalidate @submit.prevent="generate">
            <div class="form-stack">
              <div class="field">
                <label class="field__label" for="copy-name">物品名称</label>
                <input
                  id="copy-name"
                  v-model="form.name"
                  class="input"
                  type="text"
                  placeholder="例如：山地自行车"
                  maxlength="50"
                  :class="{ 'input--error': errors.name }"
                  :aria-invalid="Boolean(errors.name)"
                  @input="clearError('name')"
                />
                <p v-if="errors.name" class="field__error">{{ errors.name }}</p>
              </div>

              <div class="form-grid">
                <div class="field">
                  <label class="field__label" for="copy-condition">成色</label>
                  <select
                    id="copy-condition"
                    v-model="form.condition"
                    class="select"
                    :class="{ 'select--error': errors.condition }"
                    :aria-invalid="Boolean(errors.condition)"
                    @change="clearError('condition')"
                  >
                    <option v-for="option in CONDITION_OPTIONS" :key="option.value" :value="option.value">
                      {{ option.label }}
                    </option>
                  </select>
                  <p v-if="errors.condition" class="field__error">{{ errors.condition }}</p>
                </div>

                <div class="field">
                  <label class="field__label" for="copy-price">入手价（元）</label>
                  <input
                    id="copy-price"
                    v-model="form.purchasePrice"
                    class="input"
                    inputmode="decimal"
                    placeholder="0.00"
                    autocomplete="off"
                    :class="{ 'input--error': errors.purchasePrice }"
                    :aria-invalid="Boolean(errors.purchasePrice)"
                    @input="clearError('purchasePrice')"
                  />
                  <p v-if="errors.purchasePrice" class="field__error">{{ errors.purchasePrice }}</p>
                </div>

                <div class="field">
                  <label class="field__label" for="copy-category">分类（可选）</label>
                  <select
                    id="copy-category"
                    v-model.number="form.categoryId"
                    class="select"
                    :disabled="Boolean(categoryError)"
                  >
                    <option :value="0">不指定分类</option>
                    <option v-for="category in categories" :key="category.id" :value="category.id">
                      {{ category.name }}
                    </option>
                  </select>
                  <p v-if="categoryError" class="field__error">
                    分类加载失败：{{ categoryError }}
                    <button type="button" class="inline-link" @click="loadCategories">重新加载</button>
                  </p>
                </div>

                <div class="field">
                  <label class="field__label" for="copy-keywords">想强调的关键词（可选）</label>
                  <input
                    id="copy-keywords"
                    v-model="form.keywords"
                    class="input"
                    type="text"
                    placeholder="例如：送车锁、可小刀、适合代步"
                    maxlength="200"
                    :class="{ 'input--error': errors.keywords }"
                    :aria-invalid="Boolean(errors.keywords)"
                    @input="clearError('keywords')"
                  />
                  <p v-if="errors.keywords" class="field__error">{{ errors.keywords }}</p>
                </div>
              </div>

              <div class="copy-examples">
                <span>示例</span>
                <button
                  v-for="example in examples"
                  :key="example.name"
                  type="button"
                  class="copy-example"
                  @click="useExample(example)"
                >
                  {{ example.name }}
                </button>
              </div>

              <p v-if="error" class="notice notice--error" role="alert">{{ error }}</p>

              <button type="submit" class="btn btn--primary btn--lg btn--block" :disabled="generating">
                <Loader2 v-if="generating" :size="16" class="spin" />
                {{ generating ? '正在生成…' : '生成商品文案' }}
              </button>
            </div>
          </form>
        </section>

        <section class="copy-column" aria-live="polite">
          <div class="copy-column__head copy-column__head--row">
            <div>
              <h2>生成结果</h2>
              <p>生成后可以直接复制，或带入发布表单继续修改。</p>
            </div>
            <button v-if="result" type="button" class="btn btn--ghost btn--sm" @click="resetResult">
              <RotateCcw :size="13" /> 清空
            </button>
          </div>

          <div v-if="generating" class="copy-panel copy-panel--empty">
            <Loader2 :size="26" class="spin" />
            <h3>正在生成内容</h3>
            <p>先参考同类在售商品的价格，再组织标题和描述。</p>
          </div>

          <div v-else-if="!result" class="copy-panel copy-panel--empty">
            <Clipboard :size="26" />
            <h3>结果会出现在这里</h3>
            <p>填写左侧信息并点击生成。选择分类后，参考价会更贴近实际在售商品。</p>
            <p class="copy-empty__hint">将生成：标题、描述、参考价区间</p>
          </div>

          <div v-else class="copy-panel copy-result">
            <p v-if="result.degraded" class="notice notice--amber">
              本次结果使用了降级兜底：可能是在售样本不足，或模型暂时不可用。发布前请核对文案与价格。
            </p>

            <section class="copy-block">
              <div class="copy-block__head">
                <h3>标题</h3>
                <button type="button" class="copy-button" @click="copyText(result.title, '标题')">
                  <Copy :size="13" /> 复制
                </button>
              </div>
              <p class="copy-title">{{ result.title }}</p>
            </section>

            <section class="copy-block">
              <div class="copy-block__head">
                <h3>描述</h3>
                <button type="button" class="copy-button" @click="copyText(result.description, '描述')">
                  <Copy :size="13" /> 复制
                </button>
              </div>
              <p class="copy-description">{{ result.description }}</p>
            </section>

            <section class="copy-price-block">
              <h3>参考价建议</h3>
              <strong>{{ priceRange }}</strong>
            </section>

            <button type="button" class="btn btn--primary btn--lg btn--block" @click="applyToPublish">
              <ArrowRight :size="16" /> 套用到发布表单
            </button>
            <p class="copy-hint">套用后会带着标题、描述、分类、成色和中间价进入发布页，你可以继续修改。</p>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<style scoped>
.copy-page {
  padding: 42px 0 64px;
}

.copy-head {
  max-width: 760px;
  margin-bottom: 26px;
}

.copy-head h1 {
  margin: 0 0 10px;
  font-size: clamp(30px, 4vw, 38px);
  font-weight: 600;
  line-height: 1.25;
  letter-spacing: -0.02em;
}

.copy-head__lead {
  margin: 0 0 16px;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.85;
}

.copy-head__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}

.copy-head__note {
  color: var(--ink-faint);
  font-size: 12px;
}

.copy-layout {
  display: grid;
  grid-template-columns: minmax(0, 0.95fr) minmax(0, 1.05fr);
  align-items: start;
  gap: 28px;
}

.copy-column {
  min-width: 0;
}

.copy-column__head {
  margin-bottom: 12px;
}

.copy-column__head--row {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
}

.copy-column__head h2 {
  margin: 0 0 4px;
  font-size: 18px;
  font-weight: 600;
}

.copy-column__head p {
  margin: 0;
  color: var(--ink-faint);
  font-size: 12px;
  line-height: 1.6;
}

.copy-panel {
  padding: 22px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.copy-form .form-stack {
  gap: 16px;
}

.copy-form .form-grid {
  gap: 14px;
}

.copy-examples {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px;
  color: var(--ink-faint);
  font-size: 12px;
}

.copy-example {
  padding: 0 0 2px;
  border: 0;
  border-bottom: 1px dashed var(--line);
  color: var(--ink-soft);
  background: transparent;
  font-size: 12px;
  cursor: pointer;
}

.copy-example:hover {
  border-bottom-color: var(--accent);
  color: var(--ink);
}

.inline-link {
  padding: 0;
  border: 0;
  color: var(--accent);
  background: transparent;
  font-size: inherit;
  text-decoration: underline;
  text-underline-offset: 2px;
  cursor: pointer;
}

.copy-panel--empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 360px;
  color: var(--ink-faint);
  text-align: center;
}

.copy-panel--empty h3 {
  margin: 12px 0 6px;
  color: var(--ink);
  font-size: 16px;
  font-weight: 600;
}

.copy-panel--empty p {
  max-width: 400px;
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.8;
}

.copy-empty__hint {
  margin-top: 12px !important;
  color: var(--ink-faint) !important;
  font-size: 12px !important;
}

.copy-result > .notice {
  margin-bottom: 18px;
}

.copy-block {
  padding-bottom: 18px;
  margin-bottom: 18px;
  border-bottom: 1px solid var(--line-soft);
}

.copy-block__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
}

.copy-block__head h3 {
  margin: 0;
  color: var(--ink-faint);
  font-size: 12px;
  font-weight: 600;
}

.copy-button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 0;
  border: 0;
  color: var(--ink-soft);
  background: transparent;
  font-size: 12px;
  cursor: pointer;
}

.copy-button:hover {
  color: var(--accent);
}

.copy-title {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  line-height: 1.45;
}

.copy-description {
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.9;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.copy-price-block {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  margin-bottom: 18px;
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--bg);
}

.copy-price-block h3 {
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
  font-weight: 500;
}

.copy-price-block strong {
  color: var(--ink);
  font-size: 18px;
  font-weight: 600;
  white-space: nowrap;
}

.copy-hint {
  margin: 10px 0 0;
  color: var(--ink-faint);
  font-size: 11px;
  line-height: 1.6;
  text-align: center;
}

.spin {
  animation: copy-spin 0.9s linear infinite;
}

@keyframes copy-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 950px) {
  .copy-layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .copy-page {
    padding-top: 32px;
  }

  .copy-panel {
    padding: 17px;
  }

  .copy-column__head--row {
    align-items: flex-start;
  }

  .copy-price-block {
    align-items: flex-start;
    flex-direction: column;
    gap: 6px;
  }
}
</style>
