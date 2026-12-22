import type { NotificationItem, PageResult, UnreadCount } from '@/types/api'
import { apiRequest } from './http'
import { buildQuery } from './query'

export const notificationApi = {
  list(page = 1, size = 20) {
    return apiRequest<PageResult<NotificationItem>>(
      `/api/notifications${buildQuery({ page, size })}`,
    )
  },

  getUnreadCount() {
    return apiRequest<UnreadCount>('/api/notifications/unread-count')
  },

  markRead(id: number) {
    return apiRequest<void>(`/api/notifications/${id}/read`, { method: 'POST' })
  },

  markAllRead() {
    return apiRequest<void>('/api/notifications/read-all', { method: 'POST' })
  },
}
