import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import OrderActionButtons from '@/components/OrderActionButtons.vue'
import OrderStatusBadge from '@/components/OrderStatusBadge.vue'
import { orderActions } from '@/utils/order'

describe('OrderStatusBadge', () => {
  it.each([
    ['PENDING_SELLER', '待卖家确认', 'order-status--pending-seller'],
    ['CONFIRMED', '待交接', 'order-status--confirmed'],
    ['HANDED_OVER', '待买家确认', 'order-status--handed-over'],
    ['COMPLETED', '已完成', 'order-status--completed'],
    ['CANCELLED', '已取消', 'order-status--cancelled'],
    ['EXPIRED', '已过期', 'order-status--expired'],
  ])('renders %s with label %s', (status, label, className) => {
    const wrapper = mount(OrderStatusBadge, { props: { status } })

    expect(wrapper.text()).toContain(label)
    expect(wrapper.classes()).toContain(className)
  })

  it('falls back to the raw status for an unknown server value', () => {
    const wrapper = mount(OrderStatusBadge, { props: { status: 'NEW_SERVER_STATUS' } })

    expect(wrapper.text()).toBe('NEW_SERVER_STATUS')
  })
})

describe('OrderActionButtons', () => {
  it('renders only server-provided known actions and emits the action', async () => {
    const wrapper = mount(OrderActionButtons, {
      props: { actions: ['ACCEPT', 'CANCEL', 'UNKNOWN_ACTION'] },
    })

    const buttons = wrapper.findAll('button')
    expect(buttons.map((button) => button.text())).toEqual(['接受订单', '取消订单'])

    await buttons[0]!.trigger('click')

    expect(wrapper.emitted('action')).toEqual([['ACCEPT']])
  })

  it('deduplicates actions and preserves their server order', () => {
    expect(orderActions(['COMPLETE', 'ACCEPT', 'COMPLETE', 'NOPE'])).toEqual([
      'COMPLETE',
      'ACCEPT',
    ])
  })

  it('disables all action buttons while a request is in flight', () => {
    const wrapper = mount(OrderActionButtons, {
      props: { actions: ['HANDOVER', 'CANCEL'], busy: true },
    })

    expect(wrapper.findAll('button').every((button) => button.attributes('disabled') !== undefined)).toBe(
      true,
    )
  })

  it('renders nothing when the server gives no allowed actions', () => {
    const wrapper = mount(OrderActionButtons, { props: { actions: [] } })

    expect(wrapper.find('button').exists()).toBe(false)
  })
})
