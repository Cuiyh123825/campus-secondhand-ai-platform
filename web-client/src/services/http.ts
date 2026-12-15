import type { ApiResponse } from '@/types/api'
import { AUTH_EXPIRED_EVENT, clearStoredToken, getStoredToken } from './token'

export class ApiError extends Error {
  readonly code: number
  readonly status: number | undefined

  constructor(code: number, message: string, status?: number) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }

  get isUnauthorized(): boolean {
    return this.code === 40100 || this.status === 401
  }
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  signal?: AbortSignal
  auth?: boolean
  headers?: Record<string, string>
}

function notifyUnauthorized(): void {
  clearStoredToken()
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT))
  }
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = { ...options.headers }
  if (options.body !== undefined && !Object.keys(headers).some((key) => key.toLowerCase() === 'content-type')) {
    headers['Content-Type'] = 'application/json'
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
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: options.signal,
    })
  } catch (error) {
    if ((error as { name?: string } | null)?.name === 'AbortError') {
      throw error
    }
    throw new ApiError(0, '无法连接服务，请确认后端已启动')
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
    throw new ApiError(code, message, response.status)
  }

  return payload.data
}
