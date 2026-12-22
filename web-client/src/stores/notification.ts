import { ref } from 'vue'
import { defineStore } from 'pinia'
import { ApiError } from '@/services/http'
import { notificationApi } from '@/services/notification'
import { getStoredToken } from '@/services/token'

export const useNotificationStore = defineStore('notifications', () => {
  const unreadCount = ref(0)
  const loading = ref(false)
  let refreshPromise: Promise<void> | null = null

  async function refreshUnread(): Promise<void> {
    if (!getStoredToken()) {
      unreadCount.value = 0
      return
    }
    if (refreshPromise) {
      return refreshPromise
    }
    loading.value = true
    refreshPromise = (async () => {
      try {
        const result = await notificationApi.getUnreadCount()
        if (getStoredToken()) {
          unreadCount.value = Math.max(0, Number(result.count) || 0)
        }
      } catch (error) {
        if (error instanceof ApiError && error.isUnauthorized) {
          unreadCount.value = 0
        }
      } finally {
        loading.value = false
        refreshPromise = null
      }
    })()
    return refreshPromise
  }

  function decrementUnread(amount = 1): void {
    unreadCount.value = Math.max(0, unreadCount.value - Math.max(0, amount))
  }

  function reset(): void {
    unreadCount.value = 0
  }

  return {
    unreadCount,
    loading,
    refreshUnread,
    decrementUnread,
    reset,
  }
})
