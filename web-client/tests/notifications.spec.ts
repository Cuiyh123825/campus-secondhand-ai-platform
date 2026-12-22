import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'
import NotificationBell from '@/components/NotificationBell.vue'
import NotificationsView from '@/views/NotificationsView.vue'
import { notificationApi } from '@/services/notification'
import { clearStoredToken, setStoredToken } from '@/services/token'
import { useNotificationStore } from '@/stores/notification'
import type { NotificationItem, PageResult } from '@/types/api'

const RouterLinkStub = {
  props: ['to'],
  template: '<a class="router-link-stub"><slot /></a>',
}

const unreadNotification: NotificationItem = {
  id: 11,
  type: 'ORDER_CREATED',
  title: '有新的购买申请',
  content: '买家申请购买你的台灯',
  relatedType: 'ORDER',
  relatedId: 7,
  read: false,
  readAt: null,
  createdAt: '2026-12-21T10:00:00',
}

function pageOf(records: NotificationItem[]): PageResult<NotificationItem> {
  return { records, total: records.length, page: 1, size: 15 }
}

describe('notification experience', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    clearStoredToken()
  })

  afterEach(() => {
    vi.restoreAllMocks()
    clearStoredToken()
  })

  it('shows the unread badge, link label and 99+ cap', async () => {
    setStoredToken('jwt-token')
    const pinia = createPinia()
    setActivePinia(pinia)
    vi.spyOn(notificationApi, 'getUnreadCount').mockResolvedValue({ count: 120 })
    const store = useNotificationStore()
    await store.refreshUnread()

    const wrapper = mount(NotificationBell, {
      global: {
        plugins: [pinia],
        stubs: { RouterLink: RouterLinkStub },
      },
    })

    expect(wrapper.text()).toContain('99+')
    expect(wrapper.attributes('aria-label')).toContain('120 条未读')
  })

  it('renders notification records and marks one as read', async () => {
    setStoredToken('jwt-token')
    const pinia = createPinia()
    setActivePinia(pinia)
    vi.spyOn(notificationApi, 'list').mockResolvedValue(pageOf([unreadNotification]))
    vi.spyOn(notificationApi, 'getUnreadCount')
      .mockResolvedValueOnce({ count: 1 })
      .mockResolvedValueOnce({ count: 0 })
    const markRead = vi.spyOn(notificationApi, 'markRead').mockResolvedValue(undefined)

    const wrapper = mount(NotificationsView, {
      global: {
        plugins: [pinia],
        stubs: { RouterLink: RouterLinkStub },
      },
    })
    await flushPromises()

    expect(wrapper.text()).toContain('购买申请')
    expect(wrapper.text()).toContain('有新的购买申请')
    expect(wrapper.text()).toContain('查看订单')

    const markButton = wrapper
      .findAll('article button')
      .find((button) => button.text().includes('标为已读'))
    expect(markButton).toBeTruthy()

    await markButton!.trigger('click')
    await flushPromises()

    expect(markRead).toHaveBeenCalledWith(11)
    expect(wrapper.findAll('article button')).toHaveLength(0)
    expect(wrapper.text()).not.toContain('1 条未读')
  })

  it('does not call the unread endpoint without a stored token', async () => {
    const count = vi.spyOn(notificationApi, 'getUnreadCount')
    const store = useNotificationStore()

    await store.refreshUnread()

    expect(count).not.toHaveBeenCalled()
    expect(store.unreadCount).toBe(0)
  })
})
