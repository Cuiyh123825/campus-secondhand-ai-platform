<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ChevronLeft, ChevronRight, HeartOff } from 'lucide-vue-next'
import ProductCard from '@/components/ProductCard.vue'
import StatePanel from '@/components/StatePanel.vue'
import { useToastStore } from '@/stores/toast'
import { marketApi } from '@/services/market'
import type { FavoriteItem } from '@/types/api'

const toast = useToastStore()

const PAGE_SIZE = 9
const favorites = ref<FavoriteItem[]>([])
const page = ref(1)
const total = ref(0)
const loading = ref(false)
const error = ref('')
const busyId = ref<number | null>(null)

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / PAGE_SIZE)))

function messageOf(value: unknown, fallback: string): string {
  return value instanceof Error ? value.message : fallback
}

async function load(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    const result = await marketApi.listFavorites(page.value, PAGE_SIZE)
    favorites.value = result.records
    total.value = result.total
    if (!result.records.length && page.value > 1 && result.total > 0) {
      page.value = 1
      await load()
    }
  } catch (caught) {
    favorites.value = []
    total.value = 0
    error.value = messageOf(caught, '收藏暂时没有加载出来')
  } finally {
    loading.value = false
  }
}

async function goPage(target: number): Promise<void> {
  if (target < 1 || target > totalPages.value || target === page.value) {
    return
  }
  page.value = target
  await load()
}

async function removeFavorite(item: FavoriteItem): Promise<void> {
  if (busyId.value !== null) {
    return
  }
  busyId.value = item.id
  try {
    await marketApi.unfavoriteProduct(item.id)
    toast.push(`已取消收藏「${item.title}」`, 'info')
    await load()
  } catch (caught) {
    toast.push(messageOf(caught, '取消收藏没有成功'), 'error')
  } finally {
    busyId.value = null
  }
}

onMounted(load)
</script>

<template>
  <div class="favorites-page">
    <div class="container">
      <div class="favorites-head">
        <div>
          <p class="eyebrow">KEPT FOR LATER</p>
          <h1>我的收藏</h1>
          <p>先把心动的记下来，需要的时候再回来看看。</p>
        </div>
        <div class="favorites-head__count" aria-live="polite">
          <strong>{{ total }}</strong>
          <span>件收藏</span>
        </div>
      </div>

      <div v-if="loading" class="favorites-grid" aria-label="正在加载收藏">
        <div v-for="item in 6" :key="item" class="favorites-skeleton">
          <div class="favorites-skeleton__image"></div>
          <div class="favorites-skeleton__line"></div>
          <div class="favorites-skeleton__line favorites-skeleton__line--short"></div>
        </div>
      </div>

      <StatePanel
        v-else-if="error"
        tone="error"
        title="收藏暂时没有加载出来"
        :description="error"
        action-label="重新加载"
        @action="load"
      />

      <StatePanel
        v-else-if="!favorites.length"
        title="还没有收藏任何闲置"
        description="在商品页点一下收藏，它们就会出现在这里。"
        action-label="去校园市集逛逛"
        @action="$router.push({ name: 'market' })"
      />

      <template v-else>
        <div class="favorites-grid">
          <ProductCard v-for="item in favorites" :key="item.id" :product="item">
            <button
              type="button"
              class="favorite-remove"
              :disabled="busyId !== null"
              :title="`取消收藏 ${item.title}`"
              @click="removeFavorite(item)"
            >
              <HeartOff :size="13" /> 取消收藏
            </button>
          </ProductCard>
        </div>

        <div v-if="totalPages > 1" class="favorites-pager" aria-label="分页">
          <button
            type="button"
            class="btn btn--ghost btn--sm"
            :disabled="page <= 1"
            @click="goPage(page - 1)"
          >
            <ChevronLeft :size="15" /> 上一页
          </button>
          <span>第 {{ page }} / {{ totalPages }} 页</span>
          <button
            type="button"
            class="btn btn--ghost btn--sm"
            :disabled="page >= totalPages"
            @click="goPage(page + 1)"
          >
            下一页 <ChevronRight :size="15" />
          </button>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.favorites-page {
  padding: 46px 0 55px;
}

.favorites-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 23px;
  margin-bottom: 28px;
}

.favorites-head h1 {
  margin: 11px 0 9px;
  font-family: var(--font-display);
  font-size: clamp(37px, 4.5vw, 55px);
  letter-spacing: -0.04em;
  line-height: 1.1;
}

.favorites-head p:not(.eyebrow) {
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
}

.favorites-head__count {
  display: flex;
  align-items: baseline;
  gap: 7px;
  flex-shrink: 0;
}

.favorites-head__count strong {
  color: var(--green);
  font-family: var(--font-display);
  font-size: 44px;
  line-height: 1;
}

.favorites-head__count span {
  color: var(--ink-faint);
  font-size: 11px;
}

.favorites-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 19px;
}

.favorites-skeleton {
  overflow: hidden;
  padding-bottom: 18px;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.favorites-skeleton__image,
.favorites-skeleton__line {
  background: linear-gradient(90deg, #ede6d8 25%, #f8f4ea 50%, #ede6d8 75%);
  background-size: 200% 100%;
  animation: favorites-shimmer 1.4s ease-in-out infinite;
}

.favorites-skeleton__image {
  aspect-ratio: 4 / 3;
}

.favorites-skeleton__line {
  height: 11px;
  margin: 16px 17px 0;
  border-radius: 999px;
}

.favorites-skeleton__line--short {
  width: 48%;
  margin-top: 10px;
}

@keyframes favorites-shimmer {
  to {
    background-position: -200% 0;
  }
}

.favorite-remove {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 7px;
  border: 1px solid transparent;
  border-radius: 7px;
  color: var(--ink-soft);
  background: transparent;
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
}

.favorite-remove:hover:not(:disabled) {
  color: var(--danger);
  background: var(--danger-soft);
}

.favorite-remove:disabled {
  opacity: 0.5;
  cursor: wait;
}

.favorites-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  margin-top: 30px;
  color: var(--ink-soft);
  font-size: 12px;
}

@media (max-width: 900px) {
  .favorites-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .favorites-page {
    padding-top: 30px;
  }

  .favorites-head {
    align-items: flex-start;
    flex-direction: column;
    gap: 15px;
  }

  .favorites-grid {
    grid-template-columns: 1fr;
  }
}
</style>
