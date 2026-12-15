import { reactive, ref } from 'vue'
import { aiApi } from '@/services/ai'
import { marketApi } from '@/services/market'

export type ServiceState = 'checking' | 'up' | 'down'

export interface ServiceHealth {
  state: ServiceState
  detail: string
}

export interface ServiceHealthMap {
  market: ServiceHealth
  ai: ServiceHealth
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : '服务不可用'
}

export function useServiceHealth() {
  const statuses = reactive<ServiceHealthMap>({
    market: { state: 'checking', detail: '正在检查市场 API' },
    ai: { state: 'checking', detail: '正在检查 AI 服务' },
  })
  const refreshing = ref(false)

  async function refresh(): Promise<void> {
    refreshing.value = true
    try {
      const [market, ai] = await Promise.allSettled([marketApi.getHealth(), aiApi.getHealth()])

      if (market.status === 'fulfilled') {
        statuses.market = { state: 'up', detail: market.value.service }
      } else {
        statuses.market = { state: 'down', detail: errorMessage(market.reason) }
      }

      if (ai.status === 'fulfilled') {
        statuses.ai = { state: 'up', detail: ai.value.model || ai.value.service }
      } else {
        statuses.ai = { state: 'down', detail: errorMessage(ai.reason) }
      }
    } finally {
      refreshing.value = false
    }
  }

  return { statuses, refreshing, refresh }
}
