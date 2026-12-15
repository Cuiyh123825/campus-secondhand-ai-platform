import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError, apiRequest } from '@/services/http'
import {
  AUTH_EXPIRED_EVENT,
  clearStoredToken,
  getStoredToken,
  setStoredToken,
} from '@/services/token'

const fetchMock = vi.fn()

function reply(payload: unknown, options: { ok?: boolean; status?: number } = {}): Response {
  return {
    ok: options.ok ?? true,
    status: options.status ?? 200,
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

  it('clears the token and announces an expired session on 40100', async () => {
    setStoredToken('expired-token')
    const listener = vi.fn()
    window.addEventListener(AUTH_EXPIRED_EVENT, listener)
    fetchMock.mockResolvedValueOnce(
      reply({ code: 40100, message: '登录已过期', data: null }, { ok: false, status: 401 }),
    )

    await expect(apiRequest('/api/admin/sensitive-words')).rejects.toMatchObject({
      code: 40100,
      status: 401,
      message: '登录已过期',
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
      message: '无法连接服务，请确认后端已启动',
    })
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
      message: '请求失败（502）',
    })
  })
})
