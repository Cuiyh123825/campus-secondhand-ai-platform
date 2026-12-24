import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { aiApi } from '@/services/ai'
import { clearStoredToken, setStoredToken } from '@/services/token'

const fetchMock = vi.fn()

function reply(payload: unknown): Response {
  return {
    ok: true,
    status: 200,
    json: async () => ({ code: 0, message: 'ok', data: payload }),
  } as unknown as Response
}

function sseResponse(events: string[]): Response {
  const encoder = new TextEncoder()
  let index = 0
  return {
    ok: true,
    status: 200,
    headers: { get: (name: string) => (name.toLowerCase() === 'content-type' ? 'text/event-stream' : null) },
    body: {
      getReader: () => ({
        read: async () => {
          if (index >= events.length) {
            return { done: true, value: undefined }
          }
          const value = encoder.encode(events[index])
          index += 1
          return { done: false, value }
        },
        releaseLock: vi.fn(),
      }),
    },
  } as unknown as Response
}

function lastRequest(): { url: string; init: RequestInit } {
  const call = fetchMock.mock.calls.at(-1) as [string, RequestInit]
  return { url: call[0], init: call[1] }
}

describe('AI API authentication', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', fetchMock)
    fetchMock.mockReset()
    setStoredToken('jwt-token')
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    clearStoredToken()
  })

  it('sends the Bearer token to price advice and keeps the token out of the URL', async () => {
    fetchMock.mockResolvedValueOnce(
      reply({
        low: 80,
        mid: 95,
        high: 120,
        sampleCount: 12,
        scope: '同分类在售样本',
        confidence: 'HIGH',
        basis: '同类成交价',
        degraded: false,
        fallbackReason: null,
        explanation: '建议按中间价定价。',
      }),
    )

    await aiApi.priceAdvice({
      categoryId: 1,
      condition: 'LIKE_NEW',
      title: '台灯',
      description: '护眼台灯',
      purchasePrice: 59,
    })

    const { url, init } = lastRequest()
    expect(url).toBe('/ai-api/ai/price-advice')
    expect(url).not.toContain('token')
    expect(init.method).toBe('POST')
    expect((init.headers as Record<string, string>).Authorization).toBe('Bearer jwt-token')
    expect(JSON.parse(String(init.body))).toMatchObject({ purchasePrice: 59, categoryId: 1 })
  })

  it('sends the Bearer token to copywriting as well', async () => {
    fetchMock.mockResolvedValueOnce(
      reply({
        title: '九成新台灯',
        description: '光照明亮，适合宿舍使用。',
        suggestedPriceMin: 80,
        suggestedPriceMax: 120,
        degraded: false,
      }),
    )

    await aiApi.generateCopywriting({
      name: '台灯',
      condition: 'LIKE_NEW',
      purchasePrice: 59,
      categoryId: 1,
      keywords: '护眼',
    })

    expect((lastRequest().init.headers as Record<string, string>).Authorization).toBe(
      'Bearer jwt-token',
    )
  })

  it('adds the Authorization header to the streamed guide request without query parameters', async () => {
    fetchMock.mockResolvedValueOnce(
      sseResponse([
        'event: delta\ndata: {"text":"可以看看台灯"}\n\n',
        'event: done\ndata: {"conversationId":"c1","finishReason":"stop"}\n\n',
      ]),
    )
    const received: string[] = []

    await aiApi.streamGuide({ question: '有没有台灯？' }, { onDelta: (text) => received.push(text) })

    const { url, init } = lastRequest()
    expect(url).toBe('/ai-api/ai/guide')
    expect(url).not.toContain('token')
    expect((init.headers as Record<string, string>).Authorization).toBe('Bearer jwt-token')
    expect((init.headers as Record<string, string>)['X-Request-Id']).toMatch(/^web-/)
    expect(received).toEqual(['可以看看台灯'])
  })
})
