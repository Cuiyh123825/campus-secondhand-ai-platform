import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ReviewPanel from '@/components/ReviewPanel.vue'
import { reviewApi } from '@/services/review'
import { useAuthStore } from '@/stores/auth'
import type { CreditSummary, ReviewItem } from '@/types/api'

const credit: CreditSummary = {
  userId: 1,
  nickname: '卖家',
  reviewCount: 3,
  averageRating: 4.67,
  positiveCount: 3,
  positiveRate: 100,
  completedOrderCount: 4,
}

const review: ReviewItem = {
  id: 9,
  orderId: 5,
  reviewerId: 2,
  reviewerNickname: '买家',
  revieweeId: 1,
  revieweeNickname: '卖家',
  reviewerRole: 'BUYER',
  rating: 4,
  content: '沟通顺畅',
  createdAt: '2026-12-21T10:00:00',
}

function setup(status = 'COMPLETED') {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.user = {
    id: 2,
    username: 'buyer',
    nickname: '买家',
    role: 'USER',
    createdAt: '2026-12-01T10:00:00',
  }
  const listSpy = vi.spyOn(reviewApi, 'listReviews').mockResolvedValue([])
  const creditSpy = vi.spyOn(reviewApi, 'getCredit').mockResolvedValue(credit)
  const createSpy = vi.spyOn(reviewApi, 'createReview').mockResolvedValue(review)
  const wrapper = mount(ReviewPanel, {
    props: { orderId: 5, buyerId: 1, sellerId: 2, status },
    global: { plugins: [pinia] },
  })
  return { wrapper, listSpy, creditSpy, createSpy }
}

describe('ReviewPanel', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('shows counterpart credit and submits one review for a completed order', async () => {
    const { wrapper, listSpy, creditSpy, createSpy } = setup()
    await flushPromises()

    expect(listSpy).toHaveBeenCalledWith(5)
    expect(creditSpy).toHaveBeenCalledWith(1)
    expect(wrapper.text()).toContain('对方信用')
    expect(wrapper.text()).toContain('4.7')

    await wrapper.findAll('.review-star')[3]!.trigger('click')
    await wrapper.find('textarea').setValue('  沟通顺畅  ')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(createSpy).toHaveBeenCalledWith(5, { rating: 4, content: '沟通顺畅' })
    expect(wrapper.text()).toContain('沟通顺畅')
    expect(wrapper.text()).toContain('你已完成评价')
    expect(wrapper.find('form').exists()).toBe(false)
  })

  it('does not offer a review form before the order is completed', async () => {
    const { wrapper } = setup('CONFIRMED')
    await flushPromises()

    expect(wrapper.find('form').exists()).toBe(false)
    expect(wrapper.text()).toContain('订单完成后')
  })

  it('renders nothing for a viewer who is not a participant', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    const auth = useAuthStore()
    auth.user = {
      id: 99,
      username: 'outsider',
      nickname: '路人',
      role: 'USER',
      createdAt: '2026-12-01T10:00:00',
    }
    const listSpy = vi.spyOn(reviewApi, 'listReviews').mockResolvedValue([])
    const wrapper = mount(ReviewPanel, {
      props: { orderId: 5, buyerId: 1, sellerId: 2, status: 'COMPLETED' },
      global: { plugins: [pinia] },
    })
    await flushPromises()

    expect(listSpy).not.toHaveBeenCalled()
    expect(wrapper.find('.review-panel').exists()).toBe(false)
  })
})
