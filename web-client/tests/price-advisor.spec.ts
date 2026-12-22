import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import PriceAdvisorCard from '@/components/PriceAdvisorCard.vue'
import { aiApi } from '@/services/ai'
import { ApiError } from '@/services/http'
import type { Condition, PriceAdviceResponse } from '@/types/api'

const RouterLinkStub = {
  props: ['to'],
  template: '<a class="router-link-stub"><slot /></a>',
}

const baseProps = {
  categoryId: 1,
  condition: 'LIKE_NEW' as const,
  title: '  九成新护眼台灯  ',
  description: '  宿舍自用一年，亮度三档可调。  ',
  purchasePrice: 59,
}

const advice: PriceAdviceResponse = {
  low: 80,
  mid: 95.5,
  high: 120,
  currency: 'CNY',
  sampleCount: 12,
  scope: 'SAME_CONDITION',
  confidence: 0.86,
  basis: '近30天同分类同成色在售商品的挂牌价区间',
  degraded: true,
  fallbackReason: '样本量偏少',
  explanation: '同类商品挂牌价集中在 80 到 120 元，建议按成色取中间值。',
}

type CardProps = {
  categoryId: number | null
  condition: Condition
  title: string
  description: string
  purchasePrice: number | null
}

function mountCard(props: Partial<CardProps> = {}) {
  return mount(PriceAdvisorCard, {
    props: { ...baseProps, ...props },
    global: { stubs: { RouterLink: RouterLinkStub } },
  })
}

describe('PriceAdvisorCard', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('sends trimmed product information with the purchase price and shows the formatted advice', async () => {
    const spy = vi.spyOn(aiApi, 'priceAdvice').mockResolvedValue(advice)
    const wrapper = mountCard()

    await wrapper.findAll('button').find((button) => button.text().includes('获取 AI 估价'))!.trigger('click')
    await flushPromises()

    expect(spy).toHaveBeenCalledWith({
      categoryId: 1,
      condition: 'LIKE_NEW',
      title: '九成新护眼台灯',
      description: '宿舍自用一年，亮度三档可调。',
      purchasePrice: 59,
    })
    expect(wrapper.text()).toContain('¥80.00')
    expect(wrapper.text()).toContain('¥95.50')
    expect(wrapper.text()).toContain('¥120.00')
    expect(wrapper.text()).toContain('样本数 12')
    expect(wrapper.text()).toContain('范围 同分类同成色')
    expect(wrapper.text()).toContain('置信度 86%')
    expect(wrapper.text()).toContain('参考信息有限')
    expect(wrapper.text()).toContain('降级原因：样本量偏少')
    expect(wrapper.text()).toContain('依据：近30天同分类同成色在售商品的挂牌价区间')
    expect(wrapper.text()).toContain('同类商品挂牌价集中在 80 到 120 元')
  })

  it('allows estimation without an optional purchase price', async () => {
    const spy = vi.spyOn(aiApi, 'priceAdvice').mockResolvedValue(advice)
    const wrapper = mountCard({ purchasePrice: null })

    await wrapper.findAll('button').find((button) => button.text().includes('获取 AI 估价'))!.trigger('click')
    await flushPromises()

    expect(spy).toHaveBeenCalledWith({
      categoryId: 1,
      condition: 'LIKE_NEW',
      title: '九成新护眼台灯',
      description: '宿舍自用一年，亮度三档可调。',
      purchasePrice: null,
    })
  })

  it('handles a response without any usable reference price', async () => {
    const noPrice: PriceAdviceResponse = {
      ...advice,
      low: null,
      mid: null,
      high: null,
      currency: 'CNY',
      sampleCount: 0,
      scope: 'FALLBACK',
      confidence: 0,
      basis: 'none',
      degraded: true,
      fallbackReason: '在售样本不足 3 个，且未提供入手价',
      explanation: '暂无可用的在售价格样本，且未提供入手价，无法给出可靠的价格区间。',
    }
    vi.spyOn(aiApi, 'priceAdvice').mockResolvedValue(noPrice)
    const wrapper = mountCard({ purchasePrice: null })

    await wrapper.findAll('button').find((button) => button.text().includes('获取 AI 估价'))!.trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('范围 按入手价与成色系数估算')
    expect(wrapper.text()).toContain('暂无可采用的参考价')
    expect(wrapper.findAll('button').some((button) => button.text().includes('采用中间价'))).toBe(false)
  })

  it('emits the selected mid or high price without saving anything', async () => {
    vi.spyOn(aiApi, 'priceAdvice').mockResolvedValue(advice)
    const wrapper = mountCard()
    await wrapper.findAll('button').find((button) => button.text().includes('获取 AI 估价'))!.trigger('click')
    await flushPromises()

    await wrapper.findAll('button').find((button) => button.text().includes('采用中间价'))!.trigger('click')
    await wrapper.findAll('button').find((button) => button.text().includes('采用较高价'))!.trigger('click')

    expect(wrapper.emitted('apply')).toEqual([[95.5], [120]])
  })

  it('disables estimation until category, title and description are present', () => {
    const spy = vi.spyOn(aiApi, 'priceAdvice')
    const wrapper = mountCard({ purchasePrice: null, title: '   ' })
    const button = wrapper.findAll('button').find((candidate) => candidate.text().includes('获取 AI 估价'))

    expect(button!.attributes('disabled')).toBeDefined()
    expect(wrapper.text()).toContain('请先填写标题和描述。')
    expect(spy).not.toHaveBeenCalled()
  })

  it('shows a rate-limit message when the AI service returns 429', async () => {
    vi.spyOn(aiApi, 'priceAdvice').mockRejectedValue(new ApiError(42900, '请求过于频繁', 429))
    const wrapper = mountCard()
    await wrapper.findAll('button').find((button) => button.text().includes('获取 AI 估价'))!.trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('估价请求过于频繁，请稍后再试。')
  })

  it('shows a login prompt when the session has expired', async () => {
    vi.spyOn(aiApi, 'priceAdvice').mockRejectedValue(new ApiError(40100, '登录已过期', 401))
    const wrapper = mountCard()
    await wrapper.findAll('button').find((button) => button.text().includes('获取 AI 估价'))!.trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('登录状态已失效，请重新登录后再估价。')
    expect(wrapper.text()).toContain('去登录')
  })
})
