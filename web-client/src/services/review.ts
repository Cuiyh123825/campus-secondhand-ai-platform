import type { CreditSummary, ReviewCreateInput, ReviewItem } from '@/types/api'
import { apiRequest } from './http'

export const reviewApi = {
  listReviews(orderId: number) {
    return apiRequest<ReviewItem[]>(`/api/orders/${orderId}/reviews`)
  },

  createReview(orderId: number, input: ReviewCreateInput) {
    return apiRequest<ReviewItem>(`/api/orders/${orderId}/reviews`, {
      method: 'POST',
      body: input,
    })
  },

  getCredit(userId: number) {
    return apiRequest<CreditSummary>(`/api/users/${userId}/credit`)
  },
}
