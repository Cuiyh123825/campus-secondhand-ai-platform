import type { ApiResponse } from '@/types/api'
import { AUTH_EXPIRED_EVENT, clearStoredToken, getStoredToken } from './token'

export class ApiError extends Error {
  readonly code: number
  readonly status: number | undefined
  readonly requestId: string | undefined

  constructor(code: number, message: string, status?: number, requestId?: string) {
    super(requestId ? `${message}（请求号 ${requestId}）` : message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
    this.requestId = requestId
  }

  get isUnauthorized(): boolean {
    return this.code === 40100 || this.status === 401
  }
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  formData?: FormData
  signal?: AbortSignal
  auth?: boolean
  headers?: Record<string, string>
}

export function createRequestId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `web-${crypto.randomUUID()}`
  }
  return `web-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`
}

function notifyUnauthorized(): void {
  clearStoredToken()
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT))
  }
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = { ...options.headers }
  const hasHeader = (name: string) =>
    Object.keys(headers).some((key) => key.toLowerCase() === name)
  if (
    options.body !== undefined &&
    !options.formData &&
    !hasHeader('content-type')
  ) {
    headers['Content-Type'] = 'application/json'
  }
  const existingRequestId = Object.entries(headers).find(
    ([key]) => key.toLowerCase() === 'x-request-id',
  )
  let requestId = existingRequestId?.[1] ?? ''
  if (!existingRequestId) {
    requestId = createRequestId()
    headers['X-Request-Id'] = requestId
  }
  if (options.auth !== false) {
    const token = getStoredToken()
    if (token) {
      headers.Authorization = `Bearer ${token}`
    }
  }

  let response: Response
  try {
    response = await fetch(path, {
      method: options.method ?? 'GET',
      headers,
      body: options.formData
        ? options.formData
        : options.body === undefined
          ? undefined
          : JSON.stringify(options.body),
      signal: options.signal,
    })
  } catch (error) {
    if ((error as { name?: string } | null)?.name === 'AbortError') {
      throw error
    }
    throw new ApiError(0, '无法连接服务，请确认后端已启动', undefined, requestId)
  }

  let payload: ApiResponse<T> | null = null
  try {
    payload = (await response.json()) as ApiResponse<T>
  } catch {
    payload = null
  }

  if (!response.ok || !payload || payload.code !== 0) {
    const code = payload?.code ?? response.status
    const message = payload?.message || `请求失败（${response.status}）`
    const unauthorized = code === 40100 || response.status === 401
    if (unauthorized) {
      notifyUnauthorized()
    }
    const responseRequestId =
      response.headers?.get?.('X-Request-Id') ?? requestId
    throw new ApiError(code, message, response.status, responseRequestId)
  }

  return payload.data
}
