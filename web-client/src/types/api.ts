export interface ApiResponse<T> {
  code: number
  message: string
  data: T
}

export interface PageResult<T> {
  records: T[]
  total: number
  page: number
  size: number
}

export type Condition = 'NEW' | 'LIKE_NEW' | 'GOOD' | 'FAIR'
export type ProductStatus = 'ON_SALE' | 'OFF_SHELF' | 'RESERVED' | 'SOLD'
export type UserRole = 'USER' | 'ADMIN'

export interface UserVO {
  id: number
  username: string
  nickname: string
  role: UserRole
  createdAt: string
}

export interface LoginResponse {
  token: string
  tokenType: string
  expiresIn: number
  user: UserVO
}

export interface RegisterInput {
  username: string
  password: string
  nickname: string
}

export interface LoginInput {
  username: string
  password: string
}

export interface Category {
  id: number
  name: string
  sort: number
}

export interface ProductSummary {
  id: number
  title: string
  price: number
  originalPrice: number | null
  condition: Condition
  coverImage: string | null
  categoryId: number
  categoryName: string | null
  status: ProductStatus
  createdAt: string
}

export interface ProductDetail extends ProductSummary {
  description: string
  updatedAt: string
  userId: number
  sellerNickname: string
  favoriteCount: number
}

export interface ProductCreateInput {
  title: string
  description: string
  price: number
  originalPrice?: number | null
  categoryId: number
  condition: Condition
  coverImage?: string | null
}

export type ProductUpdateInput = ProductCreateInput

export interface ProductQuery {
  page?: number
  size?: number
  categoryId?: number
  keyword?: string
  sort?: string
}

export interface MyProductsQuery {
  page?: number
  size?: number
  status?: ProductStatus
}

export interface FavoriteState {
  favorited: boolean
  favoriteCount: number
}

export interface FavoriteItem extends ProductSummary {
  favoritedAt: string
}

export interface MessageCreateInput {
  content: string
  rootId?: number
  replyToUserId?: number
}

export interface MessageChild {
  id: number
  productId: number
  userId: number
  nickname: string
  rootId: number
  replyToUserId: number | null
  replyToNickname: string | null
  content: string
  createdAt: string
}

export interface MessageRoot {
  id: number
  productId: number
  userId: number
  nickname: string
  content: string
  createdAt: string
  children: MessageChild[]
}

export interface MessageTree {
  roots: MessageRoot[]
}

export interface MessageCreated {
  id: number
  productId: number
  userId: number
  rootId: number | null
  replyToUserId: number | null
  content: string
  createdAt: string
}

export interface HealthData {
  status: string
  service: string
  model?: string
}

export interface CopywritingInput {
  name: string
  condition: Condition
  purchasePrice: number
  categoryId?: number | null
  keywords?: string | null
}

export interface CopywritingResponse {
  title: string
  description: string
  suggestedPriceMin: number
  suggestedPriceMax: number
  degraded: boolean
}

export interface GuideInput {
  question: string
  conversationId?: string | null
  stream?: boolean
}

export interface GuideProduct {
  id: number
  title: string
  price: number
  condition: Condition
  categoryName: string
}

export interface GuideMeta {
  conversationId: string
  products: GuideProduct[]
  degraded: boolean
}

export interface GuideFallback {
  message: string
  products: GuideProduct[]
}

export interface GuideDone {
  conversationId: string
  finishReason: string
}

export interface GuideResponse {
  conversationId: string
  answer: string
  products: GuideProduct[]
  degraded: boolean
}

export interface SseEvent {
  event: string
  data: string
}

export type OrderRole = 'BUYER' | 'SELLER'
export type OrderStatus =
  | 'PENDING_SELLER'
  | 'CONFIRMED'
  | 'HANDED_OVER'
  | 'COMPLETED'
  | 'CANCELLED'
  | 'EXPIRED'
export type OrderAction = 'ACCEPT' | 'CANCEL' | 'HANDOVER' | 'COMPLETE'

export interface OrderSummary {
  id: number
  orderNo: string
  productId: number
  productTitle: string
  productPrice: number
  productCondition: Condition
  productCover: string | null
  buyerId: number
  buyerNickname: string
  sellerId: number
  sellerNickname: string
  status: OrderStatus
  role: OrderRole
  expiresAt: string | null
  createdAt: string
}

export interface OrderHistoryItem {
  fromStatus: string | null
  toStatus: string
  operatorRole: string
  reason: string | null
  createdAt: string
}

export interface OrderDetail {
  id: number
  orderNo: string
  productId: number
  productTitle: string
  productPrice: number
  productCondition: Condition
  productCover: string | null
  buyerId: number
  buyerNickname: string
  sellerId: number
  sellerNickname: string
  status: OrderStatus
  meetPlace: string | null
  meetTime: string | null
  buyerNote: string | null
  cancelReason: string | null
  expiresAt: string | null
  createdAt: string
  updatedAt: string
  allowedActions: string[]
  history: OrderHistoryItem[]
}

export interface OrderMessage {
  id: number
  orderId: number
  senderId: number
  senderNickname: string
  content: string
  createdAt: string
}

export interface ReviewItem {
  id: number
  orderId: number
  reviewerId: number
  reviewerNickname: string
  revieweeId: number
  revieweeNickname: string
  reviewerRole: 'BUYER' | 'SELLER'
  rating: number
  content: string | null
  createdAt: string
}

export interface ReviewCreateInput {
  rating: number
  content?: string | null
}

export interface CreditSummary {
  userId: number
  nickname: string
  reviewCount: number
  averageRating: number
  positiveCount: number
  positiveRate: number
  completedOrderCount: number
}

export interface OrderCreateInput {
  productId: number
  meetPlace?: string | null
  meetTime?: string | null
  buyerNote?: string | null
}

export interface OrderQuery {
  role: OrderRole
  status?: OrderStatus
  page?: number
  size?: number
}

export interface OrderMessageQuery {
  page?: number
  size?: number
}

export interface NotificationItem {
  id: number
  type: string
  title: string
  content: string
  relatedType: string | null
  relatedId: number | null
  read: boolean
  readAt: string | null
  createdAt: string
}

export interface UnreadCount {
  count: number
}

export interface FileUploadResponse {
  url: string
  originalName: string
  size: number
  contentType: string
}

export interface PriceAdviceInput {
  categoryId: number
  condition: Condition
  title: string
  description: string
  purchasePrice: number | null
}

export interface PriceAdviceResponse {
  low: number | null
  mid: number | null
  high: number | null
  currency?: string
  sampleCount: number
  scope: 'SAME_CONDITION' | 'CATEGORY' | 'ALL' | 'FALLBACK' | string
  confidence: number
  basis: string
  degraded: boolean
  fallbackReason: string | null
  explanation: string
}

export interface NegotiationInput {
  productId: number
  offer: number
  buyerMessage?: string
}

export type NegotiationAction = 'ACCEPT' | 'COUNTER' | 'WALK_AWAY'

export interface NegotiationResponse {
  productId: number
  title: string
  listingPrice: number
  offer: number
  action: NegotiationAction
  floorPrice: number
  targetPrice: number
  counterPrice: number | null
  currency: string
  scope: 'SAME_CONDITION' | 'CATEGORY' | 'ALL' | 'FALLBACK' | string
  sampleCount: number
  confidence: number
  degraded: boolean
  message: string
  fallbackReason: string | null
}
