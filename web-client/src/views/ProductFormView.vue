<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Image as ImageIcon, Save, Sparkles } from 'lucide-vue-next'
import SmartImage from '@/components/SmartImage.vue'
import StatePanel from '@/components/StatePanel.vue'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import { marketApi } from '@/services/market'
import type { Category, Condition, ProductCreateInput } from '@/types/api'
import { conditionLabel, formatPrice } from '@/utils/format'
import {
  validateProductForm,
  type FormErrors,
  type ProductFormValues,
} from '@/utils/validation'
import { CONDITION_OPTIONS } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

const isEdit = computed(() => route.name === 'product-edit')
const productId = computed(() => Number(route.params.id))
const categories = ref<Category[]>([])
const categoryError = ref('')
const loading = ref(isEdit.value)
const pageError = ref('')
const submitting = ref(false)
const errors = reactive<FormErrors>({})

const form = reactive<{
  title: string
  description: string
  price: string
  originalPrice: string
  categoryId: number
  condition: Condition
  coverImage: string
}>({
  title: '',
  description: '',
  price: '',
  originalPrice: '',
  categoryId: 0,
  condition: 'GOOD',
  coverImage: '',
})

const selectedCategoryName = computed(
  () => categories.value.find((category) => category.id === form.categoryId)?.name ?? '未选择分类',
)
const previewPrice = computed(() => formatPrice(form.price || null))
const previewTitle = computed(() => form.title.trim() || '未命名闲置')

function messageOf(value: unknown, fallback: string): string {
  return value instanceof Error ? value.message : fallback
}

function clearError(field: keyof ProductFormValues): void {
  delete errors[field]
}

async function loadCategories(): Promise<void> {
  categoryError.value = ''
  try {
    categories.value = await marketApi.getCategories()
  } catch (caught) {
    categoryError.value = messageOf(caught, '分类暂时没有加载出来')
  }
}

async function loadProduct(): Promise<void> {
  pageError.value = ''
  if (!Number.isFinite(productId.value) || productId.value <= 0) {
    pageError.value = '商品链接不正确'
    return
  }
  try {
    if (!auth.user) {
      await auth.restore()
    }
    const product = await marketApi.getProduct(productId.value)
    if (!auth.user || product.userId !== auth.user.id) {
      pageError.value = '只能编辑自己发布的商品'
      return
    }
    form.title = product.title
    form.description = product.description
    form.price = String(product.price)
    form.originalPrice = product.originalPrice === null ? '' : String(product.originalPrice)
    form.categoryId = product.categoryId
    form.condition = product.condition
    form.coverImage = product.coverImage ?? ''
  } catch (caught) {
    pageError.value = messageOf(caught, '商品暂时没有加载出来')
  }
}

function queryText(value: unknown): string {
  return typeof value === 'string' ? value : ''
}

function applyQueryPrefill(): void {
  if (isEdit.value) {
    return
  }
  const title = queryText(route.query.title).trim()
  if (title) {
    form.title = title.slice(0, 100)
  }
  const description = queryText(route.query.description).trim()
  if (description) {
    form.description = description.slice(0, 5000)
  }
  const cover = queryText(route.query.coverImage).trim()
  if (cover) {
    form.coverImage = cover.slice(0, 500)
  }
  const categoryId = Number(queryText(route.query.categoryId))
  if (
    Number.isInteger(categoryId) &&
    categoryId > 0 &&
    categories.value.some((category) => category.id === categoryId)
  ) {
    form.categoryId = categoryId
  }
  const condition = queryText(route.query.condition)
  if (CONDITION_OPTIONS.some((option) => option.value === condition)) {
    form.condition = condition as Condition
  }
  const price = queryText(route.query.price).trim()
  if (price && Number.isFinite(Number(price)) && Number(price) > 0) {
    form.price = price
  }
}

async function submit(): Promise<void> {
  pageError.value = ''
  Object.keys(errors).forEach((key) => delete errors[key])
  const candidate: ProductFormValues = {
    ...form,
    categoryId: form.categoryId || null,
  }
  const found = validateProductForm(candidate)
  Object.assign(errors, found)
  if (Object.keys(found).length) {
    return
  }
  const input: ProductCreateInput = {
    title: form.title.trim(),
    description: form.description.trim(),
    price: Number(form.price),
    originalPrice: form.originalPrice.trim() ? Number(form.originalPrice) : null,
    categoryId: form.categoryId,
    condition: form.condition,
    coverImage: form.coverImage.trim() || null,
  }

  submitting.value = true
  try {
    const saved = isEdit.value
      ? await marketApi.updateProduct(productId.value, input)
      : await marketApi.createProduct(input)
    toast.push(isEdit.value ? '闲置已更新' : '闲置已发布，祝它找到下一位主人', 'success')
    if (saved.status === 'ON_SALE') {
      await router.push({ name: 'product-detail', params: { id: saved.id } })
    } else {
      await router.push({ name: 'my-products' })
    }
  } catch (caught) {
    pageError.value = messageOf(caught, '保存失败，请检查内容后再试')
  } finally {
    submitting.value = false
  }
}

function goBack(): void {
  void router.push(isEdit.value ? { name: 'my-products' } : { name: 'market' })
}

onMounted(async () => {
  await loadCategories()
  if (isEdit.value) {
    await loadProduct()
  } else {
    applyQueryPrefill()
  }
  loading.value = false
})
</script>

<template>
  <div class="product-form-page">
    <div class="container">
      <button type="button" class="back-link" @click="goBack">
        <ArrowLeft :size="15" /> 返回{{ isEdit ? '我的闲置' : '校园市集' }}
      </button>

      <div class="product-form-head">
        <div>
          <p class="eyebrow">{{ isEdit ? 'EDIT YOUR FIND' : 'PASS IT ON' }}</p>
          <h1>{{ isEdit ? '把闲置的信息改得更清楚。' : '把它交给下一位同学。' }}</h1>
          <p>
            {{
              isEdit
                ? '更准确的描述和价格，会让有需要的人更快做决定。'
                : '写清楚成色、用途和价格，再配一个封面。发布后就会出现在校园市集里。'
            }}
          </p>
        </div>
      </div>

      <div v-if="loading" class="product-form-loading" aria-label="正在加载商品信息">
        <div class="product-form-loading__card"></div>
        <div class="product-form-loading__card product-form-loading__card--side"></div>
      </div>

      <StatePanel
        v-else-if="pageError && !form.title"
        tone="error"
        title="暂时不能编辑这件闲置"
        :description="pageError"
        action-label="回到我的闲置"
        @action="router.push({ name: 'my-products' })"
      />

      <div v-else class="product-form-grid">
        <form class="product-form card" novalidate @submit.prevent="submit">
          <p v-if="pageError" class="notice notice--error" role="alert">{{ pageError }}</p>

          <section class="form-section">
            <h2>基本信息</h2>
            <div class="form-stack">
              <div class="field">
                <label class="field__label" for="product-title">
                  标题 <small>{{ form.title.length }} / 100</small>
                </label>
                <input
                  id="product-title"
                  v-model="form.title"
                  class="input"
                  type="text"
                  placeholder="例如：九成新公路自行车，适合校园代步"
                  maxlength="100"
                  :class="{ 'input--error': errors.title }"
                  :aria-invalid="Boolean(errors.title)"
                  @input="clearError('title')"
                />
                <p v-if="errors.title" class="field__error">{{ errors.title }}</p>
              </div>

              <div class="field">
                <label class="field__label" for="product-description">
                  描述 <small>{{ form.description.length }} / 5000</small>
                </label>
                <textarea
                  id="product-description"
                  v-model="form.description"
                  class="textarea"
                  placeholder="成色、使用多久、配件是否齐全、适合什么场景、希望在哪里交易..."
                  maxlength="5000"
                  :class="{ 'textarea--error': errors.description }"
                  :aria-invalid="Boolean(errors.description)"
                  @input="clearError('description')"
                ></textarea>
                <p v-if="errors.description" class="field__error">{{ errors.description }}</p>
              </div>
            </div>
          </section>

          <section class="form-section">
            <h2>价格与分类</h2>
            <div class="form-grid">
              <div class="field">
                <label class="field__label" for="product-price">现价（元）</label>
                <input
                  id="product-price"
                  v-model="form.price"
                  class="input"
                  inputmode="decimal"
                  placeholder="0.00"
                  autocomplete="off"
                  :class="{ 'input--error': errors.price }"
                  :aria-invalid="Boolean(errors.price)"
                  @input="clearError('price')"
                />
                <p v-if="errors.price" class="field__error">{{ errors.price }}</p>
              </div>

              <div class="field">
                <label class="field__label" for="product-original-price">原价（可选）</label>
                <input
                  id="product-original-price"
                  v-model="form.originalPrice"
                  class="input"
                  inputmode="decimal"
                  placeholder="0.00"
                  autocomplete="off"
                  :class="{ 'input--error': errors.originalPrice }"
                  :aria-invalid="Boolean(errors.originalPrice)"
                  @input="clearError('originalPrice')"
                />
                <p v-if="errors.originalPrice" class="field__error">{{ errors.originalPrice }}</p>
                <p v-else class="field__hint">填写入手时的价格，方便别人判断折扣。</p>
              </div>

              <div class="field">
                <label class="field__label" for="product-category">分类</label>
                <select
                  id="product-category"
                  v-model.number="form.categoryId"
                  class="select"
                  :class="{ 'select--error': errors.categoryId }"
                  :aria-invalid="Boolean(errors.categoryId)"
                  :disabled="Boolean(categoryError)"
                  @change="clearError('categoryId')"
                >
                  <option :value="0">请选择分类</option>
                  <option v-for="category in categories" :key="category.id" :value="category.id">
                    {{ category.name }}
                  </option>
                </select>
                <p v-if="errors.categoryId" class="field__error">{{ errors.categoryId }}</p>
                <p v-else-if="categoryError" class="field__error">
                  分类加载失败：{{ categoryError }}
                  <button type="button" class="inline-link" @click="loadCategories">重新加载</button>
                </p>
              </div>

              <div class="field">
                <label class="field__label" for="product-condition">成色</label>
                <select
                  id="product-condition"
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
            </div>
          </section>

          <section class="form-section">
            <h2>封面</h2>
            <div class="field">
              <label class="field__label" for="product-cover">
                封面图片地址（可选） <small>{{ form.coverImage.length }} / 500</small>
              </label>
              <div class="cover-input">
                <ImageIcon :size="16" aria-hidden="true" />
                <input
                  id="product-cover"
                  v-model="form.coverImage"
                  class="input cover-input__input"
                  type="url"
                  placeholder="https://example.com/photo.jpg"
                  maxlength="500"
                  :class="{ 'input--error': errors.coverImage }"
                  :aria-invalid="Boolean(errors.coverImage)"
                  @input="clearError('coverImage')"
                />
              </div>
              <p v-if="errors.coverImage" class="field__error">{{ errors.coverImage }}</p>
              <p v-else class="field__hint">
                填写一个公开可访问的图片地址；留空时，页面会用智能渐变封面展示标题。
              </p>
            </div>
          </section>

          <div class="product-form__footer">
            <button type="button" class="btn btn--ghost btn--lg" :disabled="submitting" @click="goBack">
              取消
            </button>
            <button type="submit" class="btn btn--primary btn--lg" :disabled="submitting">
              <Save :size="16" /> {{ submitting ? '保存中…' : isEdit ? '保存修改' : '发布闲置' }}
            </button>
          </div>
        </form>

        <aside class="product-preview-wrap">
          <p class="eyebrow">LIVE PREVIEW</p>
          <article class="product-preview card">
            <div class="product-preview__media">
              <SmartImage :src="form.coverImage || null" :alt="previewTitle" seed="preview" />
              <span class="product-preview__pill">{{ conditionLabel(form.condition) }}</span>
            </div>
            <div class="product-preview__body">
              <span class="product-preview__category">{{ selectedCategoryName }}</span>
              <h3>{{ previewTitle }}</h3>
              <div class="product-preview__price">
                <strong>{{ previewPrice }}</strong>
                <del v-if="form.originalPrice && !errors.originalPrice">原价 ¥{{ form.originalPrice }}</del>
              </div>
            </div>
          </article>

          <div class="product-tips card">
            <Sparkles :size="19" />
            <h3>让闲置更快被看见</h3>
            <ul>
              <li>标题写清楚“是什么 + 成色 + 用途”，比只写物品名更好搜。</li>
              <li>描述里说明是否有瑕疵、配件是否齐全、交易方式与地点。</li>
              <li>价格和成色保持一致，九成新和有使用痕迹别写混。</li>
              <li>封面图尽量明亮、主体清楚，避免使用来源不明的图片。</li>
            </ul>
          </div>
        </aside>
      </div>
    </div>
  </div>
</template>

<style scoped>
.product-form-page {
  padding: 27px 0 55px;
}

.back-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border: 0;
  color: var(--ink-soft);
  background: transparent;
  font-size: 12px;
  cursor: pointer;
}

.back-link:hover {
  color: var(--green);
}

.product-form-head {
  margin: 29px 0 28px;
}

.product-form-head h1 {
  margin: 11px 0 9px;
  font-family: var(--font-display);
  font-size: clamp(35px, 4.5vw, 54px);
  letter-spacing: -0.035em;
  line-height: 1.13;
}

.product-form-head p:not(.eyebrow) {
  max-width: 610px;
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.8;
}

.product-form-loading,
.product-form-grid {
  display: grid;
  grid-template-columns: 1.25fr 0.75fr;
  align-items: start;
  gap: 23px;
}

.product-form-loading__card {
  min-height: 600px;
  border-radius: var(--radius-md);
  background: linear-gradient(90deg, #ede6d8 25%, #f8f4ea 50%, #ede6d8 75%);
  background-size: 200% 100%;
  animation: form-shimmer 1.4s ease-in-out infinite;
}

.product-form-loading__card--side {
  min-height: 340px;
}

@keyframes form-shimmer {
  to {
    background-position: -200% 0;
  }
}

.product-form {
  padding: 27px;
}

.form-section + .form-section {
  margin-top: 27px;
  padding-top: 25px;
  border-top: 1px solid var(--line-soft);
}

.form-section h2 {
  margin: 0 0 17px;
  font-family: var(--font-display);
  font-size: 24px;
  letter-spacing: -0.02em;
}

.product-form > .notice {
  margin-bottom: 18px;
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

.cover-input {
  position: relative;
}

.cover-input > svg {
  position: absolute;
  top: 50%;
  left: 13px;
  color: var(--ink-faint);
  transform: translateY(-50%);
  pointer-events: none;
}

.cover-input__input {
  padding-left: 38px;
}

.product-form__footer {
  display: flex;
  justify-content: flex-end;
  gap: 9px;
  margin-top: 30px;
  padding-top: 21px;
  border-top: 1px solid var(--line-soft);
}

.product-preview-wrap {
  position: sticky;
  top: 85px;
}

.product-preview-wrap > .eyebrow {
  margin-bottom: 11px;
}

.product-preview {
  overflow: hidden;
}

.product-preview__media {
  position: relative;
  aspect-ratio: 4 / 3;
}

.product-preview__pill {
  position: absolute;
  top: 12px;
  right: 12px;
  padding: 4px 9px;
  border-radius: 999px;
  color: #665116;
  background: var(--amber-soft);
  font-size: 10px;
  font-weight: 700;
}

.product-preview__body {
  padding: 16px 18px 20px;
}

.product-preview__category {
  color: var(--ink-soft);
  font-size: 11px;
}

.product-preview h3 {
  min-height: 1.5em;
  margin: 7px 0 13px;
  font-size: 19px;
  line-height: 1.4;
  overflow-wrap: anywhere;
}

.product-preview__price {
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.product-preview__price strong {
  color: var(--green);
  font-family: var(--font-display);
  font-size: 30px;
}

.product-preview__price del {
  color: var(--ink-faint);
  font-size: 11px;
}

.product-tips {
  margin-top: 17px;
  padding: 21px;
}

.product-tips > svg {
  color: var(--amber-deep);
}

.product-tips h3 {
  margin: 9px 0 12px;
  font-size: 15px;
}

.product-tips ul {
  display: flex;
  flex-direction: column;
  gap: 9px;
  margin: 0;
  padding-left: 17px;
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.75;
}

@media (max-width: 900px) {
  .product-form-loading,
  .product-form-grid {
    grid-template-columns: 1fr;
  }

  .product-preview-wrap {
    position: static;
    order: -1;
  }

  .product-preview {
    display: grid;
    grid-template-columns: 0.8fr 1fr;
  }

  .product-preview__media {
    aspect-ratio: auto;
    min-height: 190px;
  }
}

@media (max-width: 580px) {
  .product-form-page {
    padding-top: 18px;
  }

  .product-form {
    padding: 20px;
  }

  .product-preview {
    grid-template-columns: 1fr;
  }

  .product-preview__media {
    aspect-ratio: 4 / 3;
    min-height: 0;
  }

  .product-form__footer {
    flex-direction: column-reverse;
  }

  .product-form__footer .btn {
    width: 100%;
  }
}
</style>
