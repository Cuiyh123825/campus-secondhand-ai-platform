import type {
  Category,
  FavoriteItem,
  FavoriteState,
  FileUploadResponse,
  HealthData,
  LoginInput,
  LoginResponse,
  MessageCreateInput,
  MessageCreated,
  MessageTree,
  MyProductsQuery,
  PageResult,
  ProductCreateInput,
  ProductDetail,
  ProductQuery,
  ProductStatus,
  ProductSummary,
  RegisterInput,
  UserVO,
} from '@/types/api'
import { apiRequest } from './http'

function buildQuery(params: Record<string, string | number | undefined | null>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      search.set(key, String(value))
    }
  }
  const query = search.toString()
  return query ? `?${query}` : ''
}

export const marketApi = {
  register(input: RegisterInput) {
    return apiRequest<UserVO>('/api/auth/register', { method: 'POST', body: input, auth: false })
  },

  login(input: LoginInput) {
    return apiRequest<LoginResponse>('/api/auth/login', { method: 'POST', body: input, auth: false })
  },

  me() {
    return apiRequest<UserVO>('/api/auth/me')
  },

  getCategories() {
    return apiRequest<Category[]>('/api/categories', { auth: false })
  },

  listProducts(query: ProductQuery = {}) {
    return apiRequest<PageResult<ProductSummary>>(`/api/products${buildQuery({ ...query })}`, { auth: false })
  },

  getProduct(id: number) {
    return apiRequest<ProductDetail>(`/api/products/${id}`, { auth: false })
  },

  listMyProducts(query: MyProductsQuery = {}) {
    return apiRequest<PageResult<ProductSummary>>(`/api/products/mine${buildQuery({ ...query })}`)
  },

  createProduct(input: ProductCreateInput) {
    return apiRequest<ProductDetail>('/api/products', { method: 'POST', body: input })
  },

  updateProduct(id: number, input: ProductCreateInput) {
    return apiRequest<ProductDetail>(`/api/products/${id}`, { method: 'PUT', body: input })
  },

  changeProductStatus(id: number, status: ProductStatus) {
    return apiRequest<ProductDetail>(`/api/products/${id}/status`, { method: 'PATCH', body: { status } })
  },

  deleteProduct(id: number) {
    return apiRequest<void>(`/api/products/${id}`, { method: 'DELETE' })
  },

  favoriteProduct(id: number) {
    return apiRequest<FavoriteState>(`/api/products/${id}/favorite`, { method: 'POST' })
  },

  unfavoriteProduct(id: number) {
    return apiRequest<FavoriteState>(`/api/products/${id}/favorite`, { method: 'DELETE' })
  },

  listFavorites(page = 1, size = 12) {
    return apiRequest<PageResult<FavoriteItem>>(`/api/favorites${buildQuery({ page, size })}`)
  },

  getMessages(productId: number) {
    return apiRequest<MessageTree>(`/api/products/${productId}/messages`, { auth: false })
  },

  createMessage(productId: number, input: MessageCreateInput) {
    return apiRequest<MessageCreated>(`/api/products/${productId}/messages`, {
      method: 'POST',
      body: input,
    })
  },

  getHealth() {
    return apiRequest<HealthData>('/api/health', { auth: false })
  },

  uploadImage(file: File) {
    const form = new FormData()
    form.append('file', file)
    return apiRequest<FileUploadResponse>('/api/files', { method: 'POST', formData: form })
  },
}
