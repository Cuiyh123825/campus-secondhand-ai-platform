<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowRight,
  Clipboard,
  Copy,
  Loader2,
  Sparkles,
  WandSparkles,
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

onMounted(loadCategories)
</script>

<template>
  <div class="ai-copy-page">
    <section class="ai-copy-hero">
      <div class="container ai-copy-hero__inner">
        <div>
          <p class="eyebrow">AI COPYWRITING · FASTAPI + DEEPSEEK</p>
          <h1>让描述，<br /><em>配得上这件闲置。</em></h1>
          <p>
            输入物品名称、成色和入手价，AI 会结合同类商品价格，帮你整理出一份清楚的标题、描述和参考价建议。
            生成结果仍需要你自己核对，再决定是否发布。
          </p>
          <div class="ai-copy-hero__meta">
            <ServiceStatus />
            <span class="chip">技能 · 商品文案</span>
          </div>
        </div>
        <div class="ai-copy-hero__art" aria-hidden="true">
          <div class="copy-art__back"></div>
          <div class="copy-art__card">
            <div class="copy-art__head">
              <span class="copy-art__label"><Sparkles :size="12" /> AI 文案助手</span>
              <span>刚刚</span>
            </div>
            <div class="copy-art__line copy-art__line--title"></div>
            <div class="copy-art__line"></div>
            <div class="copy-art__line"></div>
            <div class="copy-art__line copy-art__line--short"></div>
            <div class="copy-art__price">
              <span>建议价</span>
              <strong>¥69 - ¥235</strong>
            </div>
          </div>
          <span class="copy-art__stamp">DRAFT</span>
        </div>
      </div>
    </section>

    <section class="ai-copy-body">
      <div class="container ai-copy-layout">
        <form class="ai-copy-form card" novalidate @submit.prevent="generate">
          <div class="section-heading section-heading--compact">
            <div>
              <p class="eyebrow">TELL US ABOUT IT</p>
              <h2>先说说这件东西</h2>
            </div>
          </div>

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
              <span>试试示例</span>
              <button
                v-for="example in examples"
                :key="example.name"
                type="button"
                class="chip copy-example"
                @click="useExample(example)"
              >
                {{ example.name }}
              </button>
            </div>

            <p v-if="error" class="notice notice--error" role="alert">{{ error }}</p>

            <button type="submit" class="btn btn--primary btn--lg btn--block" :disabled="generating">
              <Loader2 v-if="generating" :size="17" class="spin" />
              <WandSparkles v-else :size="17" />
              {{ generating ? '正在整理思路…' : '生成商品文案' }}
            </button>
          </div>
        </form>

        <div class="ai-copy-result-wrap" aria-live="polite">
          <div class="section-heading section-heading--compact">
            <div>
              <p class="eyebrow">SUGGESTED COPY</p>
              <h2>生成结果</h2>
            </div>
            <button v-if="result" type="button" class="btn btn--ghost btn--sm" @click="resetResult">
              <RotateCcw :size="13" /> 清空
            </button>
          </div>

          <div v-if="generating" class="ai-copy-placeholder card">
            <Loader2 :size="30" class="spin" />
            <h3>模型正在整理标题和描述</h3>
            <p>先参考同类在售商品的价格，再组织成一段自然的二手交易文案。</p>
          </div>

          <div v-else-if="!result" class="ai-copy-placeholder card">
            <div class="ai-copy-placeholder__icon"><Clipboard :size="27" /></div>
            <h3>结果会出现在这里</h3>
            <p>填写左侧信息并点击生成。建议先在分类里选一项，参考价会更贴近实际在售商品。</p>
            <div class="ai-copy-placeholder__chips">
              <span class="chip">标题</span>
              <span class="chip">描述</span>
              <span class="chip">参考价区间</span>
            </div>
          </div>

          <div v-else class="ai-copy-result card">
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
              <p class="copy-block__title">{{ result.title }}</p>
            </section>

            <section class="copy-block">
              <div class="copy-block__head">
                <h3>描述</h3>
                <button type="button" class="copy-button" @click="copyText(result.description, '描述')">
                  <Copy :size="13" /> 复制
                </button>
              </div>
              <p class="copy-block__description">{{ result.description }}</p>
            </section>

            <section class="copy-price-block">
              <div>
                <p class="eyebrow">PRICE GUIDE</p>
                <h3>参考价建议</h3>
              </div>
              <strong>{{ priceRange }}</strong>
            </section>

            <button type="button" class="btn btn--primary btn--lg btn--block" @click="applyToPublish">
              <ArrowRight :size="17" /> 套用到发布表单
            </button>
            <p class="copy-hint">套用后会带着标题、描述、分类、成色和中间价进入发布页，你可以继续修改。</p>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.ai-copy-page {
  padding-bottom: 55px;
}

.ai-copy-hero {
  padding: 52px 0 36px;
}

.ai-copy-hero__inner {
  display: grid;
  grid-template-columns: 1.06fr 0.94fr;
  align-items: center;
  gap: 42px;
}

.ai-copy-hero h1 {
  margin: 14px 0 18px;
  font-family: var(--font-display);
  font-size: clamp(39px, 5.3vw, 67px);
  letter-spacing: -0.045em;
  line-height: 1.1;
}

.ai-copy-hero h1 em {
  color: var(--green);
  font-style: normal;
  background: linear-gradient(transparent 76%, rgba(200, 154, 78, 0.34) 76%);
}

.ai-copy-hero p:not(.eyebrow) {
  max-width: 550px;
  margin: 0 0 23px;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.9;
}

.ai-copy-hero__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.ai-copy-hero__art {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 310px;
}

.copy-art__back {
  position: absolute;
  width: 275px;
  height: 235px;
  border: 1px solid rgba(200, 154, 78, 0.38);
  border-radius: 23px;
  background: linear-gradient(145deg, rgba(200, 154, 78, 0.17), rgba(255, 253, 248, 0.5));
  transform: translate(46px, -22px) rotate(7deg);
}

.copy-art__card {
  position: relative;
  z-index: 1;
  width: min(335px, 92%);
  padding: 20px;
  border: 1px solid var(--line);
  border-radius: 19px;
  background: var(--surface);
  box-shadow: var(--shadow-lg);
  transform: rotate(-2deg);
}

.copy-art__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
  color: var(--ink-faint);
  font-size: 10px;
}

.copy-art__label {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--amber-deep);
  font-weight: 700;
}

.copy-art__line {
  height: 8px;
  margin-bottom: 9px;
  border-radius: 999px;
  background: #e9e2d4;
}

.copy-art__line--title {
  width: 74%;
  height: 17px;
  margin-bottom: 16px;
  background: var(--ink);
  opacity: 0.78;
}

.copy-art__line--short {
  width: 55%;
}

.copy-art__price {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-top: 22px;
  padding-top: 13px;
  border-top: 1px solid var(--line-soft);
  color: var(--ink-faint);
  font-size: 11px;
}

.copy-art__price strong {
  color: var(--green);
  font-family: var(--font-display);
  font-size: 21px;
}

.copy-art__stamp {
  position: absolute;
  top: 10px;
  right: 15%;
  z-index: 2;
  display: grid;
  place-items: center;
  width: 61px;
  height: 61px;
  border: 1px solid rgba(137, 99, 33, 0.42);
  border-radius: 50%;
  color: var(--amber-deep);
  font-family: var(--font-display);
  font-size: 9px;
  letter-spacing: 0.16em;
  transform: rotate(12deg);
}

.ai-copy-body {
  padding-top: 8px;
}

.ai-copy-layout {
  display: grid;
  grid-template-columns: 0.95fr 1.05fr;
  align-items: start;
  gap: 23px;
}

.section-heading--compact {
  margin-bottom: 18px;
}

.section-heading--compact h2 {
  font-size: clamp(24px, 2.7vw, 32px);
}

.ai-copy-form {
  padding: 27px;
}

.ai-copy-form .form-grid {
  gap: 15px;
}

.copy-examples {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
  color: var(--ink-faint);
  font-size: 11px;
}

.copy-example {
  border: 0;
  cursor: pointer;
}

.copy-example:hover {
  color: var(--green);
  background: var(--green-soft);
}

.inline-link {
  border: 0;
  padding: 0;
  color: var(--green);
  background: transparent;
  font-size: inherit;
  font-weight: 700;
  text-decoration: underline;
  text-underline-offset: 2px;
  cursor: pointer;
}

.ai-copy-result-wrap {
  min-width: 0;
}

.ai-copy-placeholder,
.ai-copy-result {
  padding: 27px;
}

.ai-copy-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 342px;
  border-style: dashed;
  text-align: center;
}

.ai-copy-placeholder > svg,
.ai-copy-placeholder__icon {
  color: var(--amber-deep);
}

.ai-copy-placeholder__icon {
  display: grid;
  place-items: center;
  width: 57px;
  height: 57px;
  margin-bottom: 14px;
  border-radius: 50%;
  background: var(--amber-soft);
}

.ai-copy-placeholder h3 {
  margin: 10px 0 8px;
  font-size: 17px;
}

.ai-copy-placeholder p {
  max-width: 410px;
  margin: 0;
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.8;
}

.ai-copy-placeholder__chips {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px;
  margin-top: 17px;
}

.ai-copy-result > .notice {
  margin-bottom: 19px;
}

.copy-block {
  padding-bottom: 20px;
  margin-bottom: 20px;
  border-bottom: 1px solid var(--line-soft);
}

.copy-block__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 9px;
}

.copy-block h3 {
  margin: 0;
  color: var(--ink-faint);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.05em;
}

.copy-button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  border: 0;
  border-radius: 7px;
  padding: 4px 8px;
  color: var(--ink-soft);
  background: transparent;
  font-size: 11px;
  cursor: pointer;
}

.copy-button:hover {
  color: var(--green);
  background: var(--green-soft);
}

.copy-block__title {
  margin: 0;
  font-family: var(--font-display);
  font-size: 25px;
  font-weight: 700;
  line-height: 1.35;
}

.copy-block__description {
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.9;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.copy-price-block {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 18px;
  margin-bottom: 20px;
  padding: 17px;
  border-radius: 13px;
  background: var(--amber-bg);
}

.copy-price-block h3 {
  margin: 5px 0 0;
  font-size: 15px;
}

.copy-price-block strong {
  color: var(--amber-deep);
  font-family: var(--font-display);
  font-size: 22px;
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
  .ai-copy-hero__inner,
  .ai-copy-layout {
    grid-template-columns: 1fr;
  }

  .ai-copy-hero__art {
    display: none;
  }

  .ai-copy-layout {
    gap: 26px;
  }
}

@media (max-width: 560px) {
  .ai-copy-hero {
    padding-top: 38px;
  }

  .ai-copy-form,
  .ai-copy-result,
  .ai-copy-placeholder {
    padding: 20px;
  }

  .copy-price-block {
    align-items: flex-start;
    flex-direction: column;
    gap: 8px;
  }
}
</style>
