import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, apiRequest } from '@/services/http'
import {
  AUTH_EXPIRED_EVENT,
  clearStoredToken,
  getStoredToken,
  setStoredToken,
} from '@/services/token'

const fetchMock = vi.fn()

function reply(
  payload: unknown,
  options: { ok?: boolean; status?: number; requestId?: string } = {},
): Response {
  return {
    ok: options.ok ?? true,
    status: options.status ?? 200,
    headers: {
      get: (name: string) =>
        name.toLowerCase() === 'x-request-id' ? (options.requestId ?? null) : null,
    },
    json: async () => payload,
  } as unknown as Response
}

function lastInit(): RequestInit {
  return fetchMock.mock.calls.at(-1)?.[1] as RequestInit
}

describe('apiRequest', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', fetchMock)
    fetchMock.mockReset()
    clearStoredToken()
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    clearStoredToken()
  })

  it('returns the unwrapped data when code is zero', async () => {
    fetchMock.mockResolvedValueOnce(
      reply({ code: 0, message: 'ok', data: { id: 7, title: '旧书' } }),
    )

    await expect(apiRequest<{ id: number; title: string }>('/api/products/7')).resolves.toEqual({
      id: 7,
      title: '旧书',
    })
  })

  it('attaches the stored token and JSON content type for an authenticated request', async () => {
    setStoredToken('jwt-token')
    fetchMock.mockResolvedValueOnce(reply({ code: 0, message: 'ok', data: null }))

    await apiRequest('/api/products', { method: 'POST', body: { title: '台灯' } })

    const init = lastInit()
    const headers = init.headers as Record<string, string>
    expect(headers.Authorization).toBe('Bearer jwt-token')
    expect(headers['Content-Type']).toBe('application/json')
    expect(JSON.parse(String(init.body))).toEqual({ title: '台灯' })
  })

  it('does not attach a token for a public request', async () => {
    setStoredToken('jwt-token')
    fetchMock.mockResolvedValueOnce(reply({ code: 0, message: 'ok', data: [] }))

    await apiRequest('/api/categories', { auth: false })

    const headers = lastInit().headers as Record<string, string>
    expect(headers.Authorization).toBeUndefined()
  })

  it('adds an X-Request-Id and sends FormData without a JSON content type', async () => {
    setStoredToken('jwt-token')
    fetchMock.mockResolvedValueOnce(reply({ code: 0, message: 'ok', data: { url: '/api/files/a.png' } }))
    const form = new FormData()
    form.append('file', new Blob(['image'], { type: 'image/png' }), 'cover.png')

    await apiRequest('/api/files', { method: 'POST', formData: form })

    const init = lastInit()
    const headers = init.headers as Record<string, string>
    expect(headers['X-Request-Id']).toMatch(/^web-/)
    expect(headers['Content-Type']).toBeUndefined()
    expect(init.body).toBe(form)
  })

  it('clears the token and announces an expired session on 40100', async () => {
    setStoredToken('expired-token')
    const listener = vi.fn()
    window.addEventListener(AUTH_EXPIRED_EVENT, listener)
    fetchMock.mockResolvedValueOnce(
      reply(
        { code: 40100, message: '登录已过期', data: null },
        { ok: false, status: 401, requestId: 'web-test-401' },
      ),
    )

    await expect(apiRequest('/api/admin/sensitive-words')).rejects.toMatchObject({
      code: 40100,
      status: 401,
      message: '登录已过期（请求号 web-test-401）',
      requestId: 'web-test-401',
    })

    expect(getStoredToken()).toBeNull()
    expect(listener).toHaveBeenCalledTimes(1)
    window.removeEventListener(AUTH_EXPIRED_EVENT, listener)
  })

  it('maps a transport failure to an ApiError with code zero', async () => {
    fetchMock.mockRejectedValueOnce(new TypeError('fetch failed'))

    const error = await apiRequest('/api/products').catch((caught: unknown) => caught)
    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({
      code: 0,
      requestId: expect.stringMatching(/^web-/),
    })
    expect((error as ApiError).message).toMatch(
      /^无法连接服务，请确认后端已启动（请求号 web-/,
    )
  })

  it('uses the HTTP status when the body is not the unified response envelope', async () => {
    fetchMock.mockResolvedValueOnce({
      ok: false,
      status: 502,
      json: async () => {
        throw new Error('not json')
      },
    } as unknown as Response)

    await expect(apiRequest('/api/products')).rejects.toMatchObject({
      code: 502,
      status: 502,
      message: expect.stringMatching(/^请求失败（502）（请求号 web-/),
      requestId: expect.stringMatching(/^web-/),
    })
  })
})
