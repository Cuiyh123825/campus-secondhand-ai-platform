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
  SseEvent,
} from '@/types/api'
import { ApiError, apiRequest } from './http'
import { readSse } from './sse'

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

async function throwResponseError(response: Response): Promise<never> {
  let payload: ApiResponse<unknown> | null = null
  try {
    payload = (await response.json()) as ApiResponse<unknown>
  } catch {
    payload = null
  }
  throw new ApiError(
    payload?.code ?? response.status,
    payload?.message || `请求失败（${response.status}）`,
    response.status,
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
      auth: false,
    })
  },

  generateGuide(input: GuideInput) {
    return apiRequest<GuideResponse>('/ai-api/ai/guide', {
      method: 'POST',
      body: { ...input, stream: false },
      auth: false,
    })
  },

  async streamGuide(
    input: GuideInput,
    handlers: GuideStreamHandlers,
    signal?: AbortSignal,
  ): Promise<void> {
    let response: Response
    try {
      response = await fetch('/ai-api/ai/guide', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'text/event-stream',
        },
        body: JSON.stringify({ ...input, stream: true }),
        signal,
      })
    } catch (error) {
      if ((error as { name?: string } | null)?.name === 'AbortError') {
        throw error
      }
      throw new ApiError(0, '无法连接 AI 服务，请确认已启动')
    }

    if (!response.ok) {
      return throwResponseError(response)
    }

    const contentType = response.headers.get('content-type') ?? ''
    if (!response.body || !contentType.includes('text/event-stream')) {
      await throwResponseError(response)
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
