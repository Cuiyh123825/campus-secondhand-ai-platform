<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Image as ImageIcon, Save, Upload } from 'lucide-vue-next'
import PriceAdvisorCard from '@/components/PriceAdvisorCard.vue'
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
const uploadingCover = ref(false)
const coverError = ref('')
const coverFileInput = ref<HTMLInputElement | null>(null)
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
const previewTitle = computed(() => form.title.trim() || '商品标题')
const advisorPurchasePrice = computed(() => {
  const value = Number(form.originalPrice)
  return Number.isFinite(value) && value > 0 ? value : null
})

function applyAdvisorPrice(price: number): void {
  form.price = String(price)
  clearError('price')
  toast.push(`已采用建议价 ${formatPrice(price)}，保存后才会生效`, 'success')
}

function messageOf(value: unknown, fallback: string): string {
  return value instanceof Error ? value.message : fallback
}

function clearError(field: keyof ProductFormValues): void {
  delete errors[field]
}

function chooseCoverFile(): void {
  coverFileInput.value?.click()
}

async function onCoverFileSelected(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) {
    return
  }
  coverError.value = ''
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    coverError.value = '仅支持 JPG、PNG 或 WebP 图片'
    return
  }
  if (file.size > 3 * 1024 * 1024) {
    coverError.value = '图片不能超过 3MB'
    return
  }
  uploadingCover.value = true
  try {
    const uploaded = await marketApi.uploadImage(file)
    form.coverImage = uploaded.url
    clearError('coverImage')
    toast.push('图片已上传，保存后生效', 'success')
  } catch (caught) {
    coverError.value = messageOf(caught, '图片上传失败，请稍后再试')
  } finally {
    uploadingCover.value = false
  }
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
    toast.push(isEdit.value ? '商品已更新' : '商品已发布', 'success')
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
  <div class="product-form">
    <div class="container">
      <button type="button" class="back-link" @click="goBack">
        <ArrowLeft :size="14" /> 返回{{ isEdit ? '我的商品' : '商品列表' }}
      </button>

      <div class="product-form__head">
        <h1>{{ isEdit ? '编辑商品' : '发布闲置' }}</h1>
        <p>
          {{
            isEdit
              ? '修改标题、描述、价格或分类后保存。'
              : '填写商品信息后发布，发布后商品会出现在商品列表中。'
          }}
        </p>
      </div>

      <div v-if="loading" class="product-form-loading" aria-label="正在加载商品信息">
        <div class="product-form-loading__panel"></div>
        <div class="product-form-loading__panel product-form-loading__panel--side"></div>
      </div>

      <StatePanel
        v-else-if="pageError && !form.title"
        tone="error"
        title="暂时不能编辑这件商品"
        :description="pageError"
        action-label="回到我的商品"
        @action="router.push({ name: 'my-products' })"
      />

      <div v-else class="product-form__grid">
        <form class="product-form__form" novalidate @submit.prevent="submit">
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
                  placeholder="说明成色、使用时间、配件和交易方式"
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
                <p v-else class="field__hint">填写入手时的价格，方便判断折扣。</p>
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

          <div class="product-form__advisor">
            <PriceAdvisorCard
              :category-id="form.categoryId || null"
              :condition="form.condition"
              :title="form.title"
              :description="form.description"
              :purchase-price="advisorPurchasePrice"
              @apply="applyAdvisorPrice"
            />
          </div>

          <section class="form-section">
            <h2>封面</h2>
            <div class="field">
              <label class="field__label" for="product-cover">
                封面图片（可选） <small>{{ form.coverImage.length }} / 500</small>
              </label>
              <div class="cover-input">
                <ImageIcon :size="16" aria-hidden="true" />
                <input
                  id="product-cover"
                  v-model="form.coverImage"
                  class="input cover-input__input"
                  type="text"
                  placeholder="上传图片，或填写公开图片地址"
                  maxlength="500"
                  :class="{ 'input--error': errors.coverImage }"
                  :aria-invalid="Boolean(errors.coverImage)"
                  @input="clearError('coverImage')"
                />
              </div>
              <div class="cover-upload">
                <button
                  type="button"
                  class="btn btn--ghost"
                  :disabled="uploadingCover"
                  @click="chooseCoverFile"
                >
                  <Upload :size="14" />
                  {{ uploadingCover ? '上传中…' : '上传本地图片' }}
                </button>
                <input
                  ref="coverFileInput"
                  class="cover-upload__input"
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  @change="onCoverFileSelected"
                />
                <span class="field__hint">支持 JPG / PNG / WebP，最大 3MB</span>
              </div>
              <p v-if="errors.coverImage" class="field__error">{{ errors.coverImage }}</p>
              <p v-else-if="coverError" class="field__error">{{ coverError }}</p>
              <p v-else class="field__hint">
                也可以填写公开图片地址；留空时显示“暂无图片”占位。
              </p>
            </div>
          </section>

          <div class="product-form__footer">
            <button type="button" class="btn btn--ghost btn--lg" :disabled="submitting" @click="goBack">
              取消
            </button>
            <button type="submit" class="btn btn--primary btn--lg" :disabled="submitting || uploadingCover">
              <Save :size="15" /> {{ submitting ? '保存中…' : isEdit ? '保存修改' : '发布闲置' }}
            </button>
          </div>
        </form>

        <aside class="product-preview-wrap">
          <p class="preview-label">商品预览</p>
          <article class="product-preview">
            <div class="product-preview__media">
              <SmartImage :src="form.coverImage || null" :alt="previewTitle" />
              <span class="chip">{{ conditionLabel(form.condition) }}</span>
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

          <div class="product-tips">
            <h3>填写提示</h3>
            <ul>
              <li>标题说明物品、成色和用途。</li>
              <li>描述里写明瑕疵、配件和交易地点。</li>
              <li>价格与成色保持一致。</li>
              <li>封面图选择清晰、可公开访问的图片地址。</li>
            </ul>
          </div>
        </aside>
      </div>
    </div>
  </div>
</template>

<style scoped>
.product-form {
  padding: 28px 0 64px;
}

.back-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0;
  border: 0;
  color: var(--ink-soft);
  background: transparent;
  font-size: 12px;
  cursor: pointer;
}

.back-link:hover {
  color: var(--accent);
}

.product-form__head {
  margin: 17px 0 28px;
}

.product-form__head h1 {
  margin: 0 0 8px;
  font-size: clamp(28px, 3.4vw, 36px);
  font-weight: 600;
  line-height: 1.25;
  letter-spacing: -0.02em;
}

.product-form__head p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.8;
}

.product-form__grid {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(0, 0.8fr);
  gap: 48px;
  align-items: start;
}

.product-form__form {
  min-width: 0;
}

.form-section {
  padding: 22px 0;
  border-top: 1px solid var(--line);
}

.form-section h2 {
  margin: 0 0 16px;
  font-size: 16px;
  font-weight: 600;
}

.product-form .form-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.product-form .form-stack {
  gap: 16px;
}

.product-form__advisor {
  padding: 22px 0;
  border-top: 1px solid var(--line);
}

.cover-input {
  position: relative;
}

.cover-input > svg {
  position: absolute;
  top: 50%;
  left: 12px;
  transform: translateY(-50%);
  color: var(--ink-faint);
}

.cover-input__input {
  padding-left: 36px;
}

.cover-upload {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 10px;
}

.cover-upload__input {
  display: none;
}

.product-form__footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding-top: 18px;
  border-top: 1px solid var(--line);
}

.product-preview-wrap {
  position: sticky;
  top: 96px;
  min-width: 0;
}

.preview-label {
  margin: 0 0 12px;
  color: var(--ink-faint);
  font-size: 12px;
}

.product-preview {
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.product-preview__media {
  position: relative;
  aspect-ratio: 4 / 3;
  background: var(--surface-muted);
}

.product-preview__media .chip {
  position: absolute;
  top: 10px;
  right: 10px;
  background: rgba(255, 255, 255, 0.92);
}

.product-preview__body {
  padding: 14px;
}

.product-preview__category {
  color: var(--ink-faint);
  font-size: 12px;
}

.product-preview h3 {
  margin: 5px 0 10px;
  overflow: hidden;
  font-size: 15px;
  font-weight: 500;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.product-preview__price {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.product-preview__price strong {
  font-size: 18px;
  font-weight: 600;
}

.product-preview__price del {
  color: var(--ink-faint);
  font-size: 12px;
}

.product-tips {
  margin-top: 26px;
  padding-top: 18px;
  border-top: 1px solid var(--line);
}

.product-tips h3 {
  margin: 0 0 10px;
  font-size: 13px;
  font-weight: 600;
}

.product-tips ul {
  margin: 0;
  padding: 0;
  list-style: none;
}

.product-tips li {
  position: relative;
  margin-bottom: 7px;
  padding-left: 11px;
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.7;
}

.product-tips li::before {
  position: absolute;
  top: 0.75em;
  left: 0;
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: var(--ink-faint);
  content: '';
}

.product-form-loading {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(0, 0.8fr);
  gap: 48px;
}

.product-form-loading__panel {
  height: 460px;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  background: var(--surface-muted);
  animation: form-pulse 1.2s ease-in-out infinite;
}

.product-form-loading__panel--side {
  height: 300px;
}

@keyframes form-pulse {
  50% {
    opacity: 0.55;
  }
}

@media (max-width: 900px) {
  .product-form__grid,
  .product-form-loading {
    grid-template-columns: 1fr;
    gap: 28px;
  }

  .product-preview-wrap {
    position: static;
    max-width: 420px;
  }
}

@media (max-width: 640px) {
  .product-form__head h1 {
    font-size: 28px;
  }

  .product-form .form-grid {
    grid-template-columns: 1fr;
  }

  .product-form__footer {
    flex-direction: column-reverse;
    align-items: stretch;
  }

  .product-form__footer .btn {
    width: 100%;
    justify-content: center;
  }
}
</style>
