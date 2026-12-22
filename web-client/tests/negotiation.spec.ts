import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import NegotiationPanel from '@/components/NegotiationPanel.vue'
import { aiApi } from '@/services/ai'
import type { NegotiationResponse, ProductSummary } from '@/types/api'

const product: ProductSummary = {
  id: 1,
  title: '九成新山地自行车',
  price: 600,
  originalPrice: 1000,
  condition: 'LIKE_NEW',
  coverImage: null,
  categoryId: 4,
  categoryName: '运动户外',
  status: 'ON_SALE',
  createdAt: '2026-12-01T10:00:00',
}

const response: NegotiationResponse = {
  productId: 1,
  title: product.title,
  listingPrice: 600,
  offer: 540,
  action: 'COUNTER',
  floorPrice: 480,
  targetPrice: 550,
  counterPrice: 550,
  currency: 'CNY',
  scope: 'SAME_CONDITION',
  sampleCount: 8,
  confidence: 0.82,
  degraded: false,
  message: '这款车成色不错，最低 550 元可以出，你考虑一下。',
  fallbackReason: null,
}

describe('NegotiationPanel', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('sends the offer and buyer message, then shows the seller recommendation', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    const spy = vi.spyOn(aiApi, 'negotiate').mockResolvedValue(response)
    const wrapper = mount(NegotiationPanel, {
      props: { product },
      global: { plugins: [pinia] },
    })

    await wrapper.find('input[type="number"]').setValue('540')
    await wrapper.find('input[type="text"]').setValue('  能便宜一点吗？  ')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(spy).toHaveBeenCalledWith({
      productId: 1,
      offer: 540,
      buyerMessage: '能便宜一点吗？',
    })
    expect(wrapper.text()).toContain('建议还价')
    expect(wrapper.text()).toContain('¥550.00')
    expect(wrapper.text()).toContain('样本 8')
    expect(wrapper.text()).toContain('置信度 82%')
    expect(wrapper.text()).toContain(response.message)
  })

  it('emits close when the close button is clicked', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    const wrapper = mount(NegotiationPanel, {
      props: { product },
      global: { plugins: [pinia] },
    })

    await wrapper.find('button[aria-label="关闭议价助手"]').trigger('click')

    expect(wrapper.emitted('close')).toEqual([[]])
  })
})
