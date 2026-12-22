import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import AdminView from '@/views/AdminView.vue'
import { adminApi, type AdminUserItem, type ReportItem } from '@/services/admin'

const report: ReportItem = {
  id: 1,
  reporterId: 7,
  reporterNickname: '举报人',
  targetType: 'PRODUCT',
  targetId: 12,
  targetLabel: '九成新自行车',
  reason: '疑似虚假描述',
  status: 'OPEN',
  handlerId: null,
  handleNote: null,
  createdAt: '2026-12-21T10:00:00',
  handledAt: null,
}

const user: AdminUserItem = {
  id: 8,
  username: 'seller',
  nickname: '卖家',
  role: 'USER',
  disabled: false,
  createdAt: '2026-12-01T10:00:00',
}

function setup() {
  const pinia = createPinia()
  setActivePinia(pinia)
  const reports = vi.spyOn(adminApi, 'listReports').mockResolvedValue({
    records: [report], total: 1, page: 1, size: 20,
  })
  const resolve = vi.spyOn(adminApi, 'resolveReport').mockResolvedValue({
    ...report, status: 'RESOLVED', handleNote: '确认违规',
  })
  const users = vi.spyOn(adminApi, 'listUsers').mockResolvedValue({
    records: [user], total: 1, page: 1, size: 20,
  })
  const disable = vi.spyOn(adminApi, 'setUserDisabled').mockResolvedValue({
    ...user, disabled: true,
  })
  const wrapper = mount(AdminView, { global: { plugins: [pinia] } })
  return { wrapper, reports, resolve, users, disable }
}

describe('AdminView', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('shows the open report queue and resolves a report with an audit note', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const { wrapper, reports, resolve } = setup()
    await flushPromises()

    expect(reports).toHaveBeenCalledWith('OPEN')
    expect(wrapper.text()).toContain('九成新自行车')
    await wrapper.find('input[aria-label="处理说明"]').setValue('确认违规')
    await wrapper.findAll('button').find((button) => button.text() === '下架商品')!.trigger('click')
    await flushPromises()

    expect(resolve).toHaveBeenCalledWith(1, 'TAKE_DOWN_PRODUCT', '确认违规')
  })

  it('loads users and can disable an active account after confirmation', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const { wrapper, users, disable } = setup()
    await flushPromises()

    await wrapper.findAll('button').find((button) => button.text() === '用户管理')!.trigger('click')
    await flushPromises()
    expect(users).toHaveBeenCalledWith('')
    await wrapper.findAll('button').find((button) => button.text() === '禁用')!.trigger('click')
    await flushPromises()

    expect(disable).toHaveBeenCalledWith(8, true)
  })
})
