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
  <div class="favorites">
    <div class="container">
      <div class="favorites__head">
        <div>
          <h1>我的收藏</h1>
          <p>收藏的商品会保留在这里，商品下架后仍可查看。</p>
        </div>
        <span class="favorites__count" aria-live="polite">共 {{ total }} 件</span>
      </div>

      <div v-if="loading" class="favorites__grid" aria-label="正在加载收藏">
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
        title="还没有收藏任何商品"
        description="在商品详情页点击收藏，收藏的商品会出现在这里。"
        action-label="去商品列表看看"
        @action="$router.push({ name: 'market' })"
      />

      <template v-else>
        <div class="favorites__grid">
          <ProductCard v-for="item in favorites" :key="item.id" :product="item">
            <button
              type="button"
              class="favorite-remove"
              :disabled="busyId !== null"
              :title="`取消收藏 ${item.title}`"
              @click="removeFavorite(item)"
            >
              <HeartOff :size="12" /> 取消收藏
            </button>
          </ProductCard>
        </div>

        <div v-if="totalPages > 1" class="favorites__pager" aria-label="分页">
          <button
            type="button"
            class="btn btn--ghost btn--sm"
            :disabled="page <= 1"
            @click="goPage(page - 1)"
          >
            <ChevronLeft :size="14" /> 上一页
          </button>
          <span>第 {{ page }} / {{ totalPages }} 页</span>
          <button
            type="button"
            class="btn btn--ghost btn--sm"
            :disabled="page >= totalPages"
            @click="goPage(page + 1)"
          >
            下一页 <ChevronRight :size="14" />
          </button>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.favorites {
  padding: 46px 0 64px;
}

.favorites__head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 26px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--line);
}

.favorites__head h1 {
  margin: 0 0 8px;
  font-size: clamp(30px, 4vw, 38px);
  font-weight: 600;
  line-height: 1.25;
  letter-spacing: -0.02em;
}

.favorites__head p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 14px;
  line-height: 1.8;
}

.favorites__count {
  flex-shrink: 0;
  color: var(--ink-faint);
  font-size: 12px;
}

.favorites__grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
}

.favorite-remove {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px 0;
  border: 0;
  color: var(--ink-soft);
  background: transparent;
  font-size: 12px;
  cursor: pointer;
}

.favorite-remove:hover:not(:disabled) {
  color: var(--danger);
}

.favorite-remove:disabled {
  cursor: wait;
  opacity: 0.55;
}

.favorites-skeleton {
  overflow: hidden;
  padding-bottom: 16px;
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-md);
  background: var(--surface);
}

.favorites-skeleton__image,
.favorites-skeleton__line {
  background: var(--surface-muted);
  animation: favorites-pulse 1.2s ease-in-out infinite;
}

.favorites-skeleton__image {
  aspect-ratio: 4 / 3;
  border-bottom: 1px solid var(--line-soft);
}

.favorites-skeleton__line {
  height: 10px;
  margin: 14px 14px 0;
  border-radius: 2px;
}

.favorites-skeleton__line--short {
  width: 50%;
  margin-top: 8px;
}

@keyframes favorites-pulse {
  50% {
    opacity: 0.55;
  }
}

.favorites__pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  margin-top: 36px;
  color: var(--ink-faint);
  font-size: 13px;
}

@media (max-width: 960px) {
  .favorites__grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .favorites {
    padding-top: 34px;
  }

  .favorites__head {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .favorites__head h1 {
    font-size: 30px;
  }

  .favorites__grid {
    grid-template-columns: 1fr;
  }

  .favorites__pager {
    justify-content: space-between;
    gap: 8px;
  }
}
</style>
