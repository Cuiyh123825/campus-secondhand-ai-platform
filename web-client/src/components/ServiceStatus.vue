<script setup lang="ts">
import { onMounted } from 'vue'
import { RefreshCw } from 'lucide-vue-next'
import { useServiceHealth } from '@/composables/useServiceHealth'

const { statuses, refreshing, refresh } = useServiceHealth()

const stateLabel = {
  checking: '检查中',
  up: '正常',
  down: '离线',
} as const

onMounted(refresh)
</script>

<template>
  <div class="service-status" role="status" aria-live="polite">
    <span
      class="service-status__item"
      :class="`service-status__item--${statuses.market.state}`"
      :title="statuses.market.detail"
    >
      <span class="service-status__dot"></span>
      市场 API
      <small>{{ stateLabel[statuses.market.state] }}</small>
    </span>
    <span
      class="service-status__item"
      :class="`service-status__item--${statuses.ai.state}`"
      :title="statuses.ai.detail"
    >
      <span class="service-status__dot"></span>
      AI 服务
      <small>{{ stateLabel[statuses.ai.state] }}</small>
    </span>
    <button
      type="button"
      class="service-status__refresh"
      :class="{ 'is-spinning': refreshing }"
      aria-label="刷新服务状态"
      :disabled="refreshing"
      @click="refresh"
    >
      <RefreshCw :size="13" />
    </button>
  </div>
</template>

<style scoped>
.service-status {
  display: inline-flex;
  align-items: center;
  gap: 14px;
}

.service-status__item {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--ink-soft);
  font-size: 12px;
  white-space: nowrap;
}

.service-status__item small {
  color: var(--ink-faint);
  font-size: 11px;
}

.service-status__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--ink-faint);
}

.service-status__item--up .service-status__dot {
  background: #2f8a5c;
}

.service-status__item--down .service-status__dot {
  background: var(--danger);
}

.service-status__item--checking .service-status__dot {
  animation: pulse-dot 1.2s ease-in-out infinite;
  background: var(--warning);
}

.service-status__refresh {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border: 0;
  border-radius: var(--radius-sm);
  color: var(--ink-faint);
  background: transparent;
  cursor: pointer;
}

.service-status__refresh:hover {
  color: var(--ink);
  background: var(--surface-muted);
}

.service-status__refresh.is-spinning svg {
  animation: spin 0.9s linear infinite;
}

@keyframes pulse-dot {
  50% {
    opacity: 0.35;
  }
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 520px) {
  .service-status {
    flex-wrap: wrap;
    gap: 8px 12px;
  }
}
</style>
