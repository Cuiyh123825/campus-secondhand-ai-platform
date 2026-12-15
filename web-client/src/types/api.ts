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
export type ProductStatus = 'ON_SALE' | 'OFF_SHELF'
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
