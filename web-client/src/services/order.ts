import type {
  OrderCreateInput,
  OrderDetail,
  OrderMessage,
  OrderMessageQuery,
  OrderQuery,
  OrderSummary,
  PageResult,
} from '@/types/api'
import { apiRequest } from './http'
import { buildQuery } from './query'

function actionRequest(
  orderId: number,
  action: 'accept' | 'cancel' | 'handover' | 'complete',
  idempotencyKey: string,
  body?: unknown,
) {
  return apiRequest<OrderDetail>(`/api/orders/${orderId}/${action}`, {
    method: 'POST',
    body,
    headers: { 'Idempotency-Key': idempotencyKey },
  })
}

export const orderApi = {
  createOrder(input: OrderCreateInput, idempotencyKey: string) {
    return apiRequest<OrderDetail>('/api/orders', {
      method: 'POST',
      body: input,
      headers: { 'Idempotency-Key': idempotencyKey },
    })
  },

  listOrders(query: OrderQuery) {
    return apiRequest<PageResult<OrderSummary>>(`/api/orders${buildQuery({ ...query })}`)
  },

  getOrder(orderId: number) {
    return apiRequest<OrderDetail>(`/api/orders/${orderId}`)
  },

  acceptOrder(orderId: number, idempotencyKey: string) {
    return actionRequest(orderId, 'accept', idempotencyKey)
  },

  cancelOrder(orderId: number, reason: string, idempotencyKey: string) {
    return actionRequest(orderId, 'cancel', idempotencyKey, { reason })
  },

  handoverOrder(orderId: number, idempotencyKey: string) {
    return actionRequest(orderId, 'handover', idempotencyKey)
  },

  completeOrder(orderId: number, idempotencyKey: string) {
    return actionRequest(orderId, 'complete', idempotencyKey)
  },

  listMessages(orderId: number, query: OrderMessageQuery = {}) {
    return apiRequest<PageResult<OrderMessage>>(
      `/api/orders/${orderId}/messages${buildQuery({ ...query })}`,
    )
  },

  sendMessage(orderId: number, content: string) {
    return apiRequest<OrderMessage>(`/api/orders/${orderId}/messages`, {
      method: 'POST',
      body: { content },
    })
  },
}
