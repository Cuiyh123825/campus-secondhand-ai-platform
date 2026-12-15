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
</script>

<template>
  <article class="product-card">
    <component
      :is="linkable ? RouterLink : 'div'"
      class="product-card__main"
      v-bind="linkable ? { to: { name: 'product-detail', params: { id: product.id } } } : {}"
    >
      <div class="product-card__media">
        <SmartImage :src="product.coverImage" :alt="product.title" />
      </div>
      <div class="product-card__body">
        <div class="product-card__meta">
          <span class="product-card__category">{{ product.categoryName || '未分类' }}</span>
          <span class="product-card__condition">{{ conditionLabel(product.condition) }}</span>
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
        <span v-if="linkable" class="product-card__more">查看 <ArrowUpRight :size="13" /></span>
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
  transition: border-color 150ms ease;
}

.product-card:hover {
  border-color: #b7c4ba;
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
  border-bottom: 1px solid var(--line-soft);
}

.product-card__body {
  padding: 14px 15px 12px;
}

.product-card__meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 8px;
}

.product-card__category {
  overflow: hidden;
  color: var(--ink-faint);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.product-card__condition {
  flex-shrink: 0;
  padding: 1px 6px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  color: var(--ink-soft);
  font-size: 11px;
  line-height: 1.5;
}

.product-card__title {
  display: -webkit-box;
  min-height: 2.9em;
  margin: 0 0 10px;
  overflow: hidden;
  color: var(--ink);
  font-size: 15px;
  font-weight: 600;
  line-height: 1.45;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.product-card__price-row {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.product-card__price {
  color: var(--ink);
  font-size: 18px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
}

.product-card__original {
  color: var(--ink-faint);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}

.product-card__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-height: 38px;
  margin-top: auto;
  padding: 7px 15px 9px;
  border-top: 1px solid var(--line-soft);
}

.product-card__status {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--accent);
  font-size: 12px;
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
  gap: 2px;
  color: var(--ink-soft);
  font-size: 12px;
  font-weight: 500;
}

@media (max-width: 640px) {
  .product-card__body {
    padding: 13px 13px 11px;
  }

  .product-card__footer {
    padding: 7px 13px 9px;
  }
}
</style>
