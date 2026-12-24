import type {
  ApiResponse,
  CopywritingInput,
  CopywritingResponse,
  GuideDone,
  GuideFallback,
  GuideInput,
  GuideMeta,
  GuideResponse,
  HealthData,
  PriceAdviceInput,
  PriceAdviceResponse,
  NegotiationInput,
  NegotiationResponse,
  SseEvent,
} from '@/types/api'
import { ApiError, apiRequest, createRequestId } from './http'
import { readSse } from './sse'
import { AUTH_EXPIRED_EVENT, clearStoredToken, getStoredToken } from './token'

export interface GuideStreamHandlers {
  onMeta?: (payload: GuideMeta) => void
  onDelta?: (text: string) => void
  onFallback?: (payload: GuideFallback) => void
  onError?: (message: string) => void
  onDone?: (payload: GuideDone) => void
}

function parseData<T>(event: SseEvent): T | null {
  try {
    return JSON.parse(event.data) as T
  } catch {
    return null
  }
}

async function throwResponseError(
  response: Response,
  requestId?: string,
): Promise<never> {
  let payload: ApiResponse<unknown> | null = null
  try {
    payload = (await response.json()) as ApiResponse<unknown>
  } catch {
    payload = null
  }
  if (response.status === 401) {
    clearStoredToken()
    if (typeof window !== 'undefined') {
      window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT))
    }
  }
  throw new ApiError(
    payload?.code ?? response.status,
    payload?.message || `请求失败（${response.status}）`,
    response.status,
    response.headers?.get?.('X-Request-Id') ?? requestId,
  )
}

export const aiApi = {
  getHealth() {
    return apiRequest<HealthData>('/ai-health', { auth: false })
  },

  generateCopywriting(input: CopywritingInput) {
    return apiRequest<CopywritingResponse>('/ai-api/ai/copywriting', {
      method: 'POST',
      body: input,
    })
  },

  generateGuide(input: GuideInput) {
    return apiRequest<GuideResponse>('/ai-api/ai/guide', {
      method: 'POST',
      body: { ...input, stream: false },
    })
  },

  priceAdvice(input: PriceAdviceInput) {
    return apiRequest<PriceAdviceResponse>('/ai-api/ai/price-advice', {
      method: 'POST',
      body: input,
    })
  },

  negotiate(input: NegotiationInput) {
    return apiRequest<NegotiationResponse>('/ai-api/ai/negotiate', {
      method: 'POST',
      body: input,
    })
  },

  async streamGuide(
    input: GuideInput,
    handlers: GuideStreamHandlers,
    signal?: AbortSignal,
  ): Promise<void> {
    let response: Response
    const requestId = createRequestId()
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
      'X-Request-Id': requestId,
    }
    const token = getStoredToken()
    if (token) {
      headers.Authorization = `Bearer ${token}`
    }
    try {
      response = await fetch('/ai-api/ai/guide', {
        method: 'POST',
        headers,
        body: JSON.stringify({ ...input, stream: true }),
        signal,
      })
    } catch (error) {
      if ((error as { name?: string } | null)?.name === 'AbortError') {
        throw error
      }
      throw new ApiError(0, '无法连接 AI 服务，请确认已启动', undefined, requestId)
    }

    if (!response.ok) {
      return throwResponseError(response, requestId)
    }

    const contentType = response.headers.get('content-type') ?? ''
    if (!response.body || !contentType.includes('text/event-stream')) {
      await throwResponseError(response, requestId)
    }

    await readSse(
      response,
      (event) => {
        switch (event.event) {
          case 'meta': {
            const payload = parseData<GuideMeta>(event)
            if (payload) {
              handlers.onMeta?.(payload)
            } else {
              handlers.onError?.('服务返回了无法解析的商品摘要')
            }
            break
          }
          case 'delta': {
            const payload = parseData<{ text: string }>(event)
            if (payload && typeof payload.text === 'string') {
              handlers.onDelta?.(payload.text)
            }
            break
          }
          case 'fallback': {
            const payload = parseData<GuideFallback>(event)
            if (payload) {
              handlers.onFallback?.(payload)
            }
            break
          }
          case 'error': {
            const payload = parseData<{ message?: string }>(event)
            handlers.onError?.(payload?.message || '回答生成中断，请稍后再试')
            break
          }
          case 'done': {
            const payload = parseData<GuideDone>(event)
            if (payload) {
              handlers.onDone?.(payload)
            }
            break
          }
          default:
            break
        }
      },
      signal,
    )
  },
}
