<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { ArrowUpRight } from 'lucide-vue-next'
import type { FavoriteItem, ProductSummary } from '@/types/api'
import { conditionLabel, formatPrice, statusLabel } from '@/utils/format'
import SmartImage from './SmartImage.vue'

const props = withDefaults(
  defineProps<{
    product: ProductSummary | FavoriteItem
    interactive?: boolean
  }>(),
  { interactive: true },
)

const isOnSale = computed(() => props.product.status === 'ON_SALE')
const linkable = computed(() => props.interactive && isOnSale.value)
const conditionClass = computed(() => `condition-pill--${props.product.condition.toLowerCase()}`)
</script>

<template>
  <article class="product-card">
    <component
      :is="linkable ? RouterLink : 'div'"
      class="product-card__main"
      v-bind="linkable ? { to: { name: 'product-detail', params: { id: product.id } } } : {}"
    >
      <div class="product-card__media">
        <SmartImage :src="product.coverImage" :alt="product.title" :seed="String(product.id)" />
      </div>
      <div class="product-card__body">
        <div class="product-card__meta">
          <span class="product-card__category">{{ product.categoryName || '未分类' }}</span>
          <span class="condition-pill" :class="conditionClass">{{ conditionLabel(product.condition) }}</span>
        </div>
        <h3 class="product-card__title">{{ product.title }}</h3>
        <div class="product-card__price-row">
          <strong class="product-card__price">{{ formatPrice(product.price) }}</strong>
          <del v-if="product.originalPrice" class="product-card__original">{{ formatPrice(product.originalPrice) }}</del>
        </div>
      </div>
    </component>

    <div class="product-card__footer">
      <span class="product-card__status" :class="{ 'product-card__status--off': !isOnSale }">
        <span class="status-dot"></span>{{ statusLabel(product.status) }}
      </span>
      <slot>
        <span v-if="linkable" class="product-card__more">查看 <ArrowUpRight :size="14" /></span>
        <span v-else-if="isOnSale" class="product-card__more">演示</span>
      </slot>
    </div>
  </article>
</template>

<style scoped>
.product-card {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
  transition:
    transform 180ms ease,
    box-shadow 180ms ease,
    border-color 180ms ease;
}

.product-card:hover {
  transform: translateY(-4px);
  border-color: rgba(36, 92, 67, 0.35);
  box-shadow: var(--shadow-md);
}

.product-card__main {
  display: block;
  color: inherit;
  text-decoration: none;
}

div.product-card__main {
  cursor: default;
}

.product-card__media {
  aspect-ratio: 4 / 3;
  overflow: hidden;
}

.product-card__media :deep(.smart-image) img {
  transition: transform 500ms ease;
}

.product-card:hover .product-card__media :deep(.smart-image) img {
  transform: scale(1.04);
}

.product-card__body {
  padding: 16px 18px 12px;
}

.product-card__meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 9px;
}

.product-card__category {
  overflow: hidden;
  color: var(--ink-soft);
  font-size: 12px;
  letter-spacing: 0.04em;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.condition-pill {
  flex-shrink: 0;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  line-height: 1.4;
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

.product-card__title {
  display: -webkit-box;
  min-height: 2.9em;
  margin: 0 0 12px;
  overflow: hidden;
  color: var(--ink);
  font-size: 16px;
  font-weight: 700;
  line-height: 1.45;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.product-card__price-row {
  display: flex;
  align-items: baseline;
  gap: 9px;
}

.product-card__price {
  color: var(--green);
  font-family: var(--font-display);
  font-size: 21px;
  font-weight: 700;
  letter-spacing: -0.02em;
}

.product-card__original {
  color: var(--ink-faint);
  font-size: 12px;
}

.product-card__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-height: 40px;
  margin-top: auto;
  padding: 7px 18px 10px;
  border-top: 1px solid var(--line-soft);
}

.product-card__status {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--green);
  font-size: 11px;
  font-weight: 600;
}

.product-card__status--off {
  color: var(--ink-faint);
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}

.product-card__more {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--ink-soft);
  font-size: 12px;
  font-weight: 600;
}

@media (max-width: 640px) {
  .product-card__body {
    padding: 14px 14px 10px;
  }

  .product-card__footer {
    padding: 7px 14px 10px;
  }

  .product-card__title {
    font-size: 15px;
  }
}
</style>
