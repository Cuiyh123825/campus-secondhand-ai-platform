import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import type { LoginInput, LoginResponse, RegisterInput, UserVO } from '@/types/api'
import { ApiError } from '@/services/http'
import { marketApi } from '@/services/market'
import { clearStoredToken, getStoredToken, setStoredToken } from '@/services/token'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(getStoredToken())
  const user = ref<UserVO | null>(null)
  const loading = ref(false)

  const isAuthenticated = computed(() => Boolean(token.value))
  const isAdmin = computed(() => user.value?.role === 'ADMIN')

  async function login(input: LoginInput): Promise<LoginResponse> {
    loading.value = true
    try {
      const response = await marketApi.login(input)
      token.value = response.token
      setStoredToken(response.token)
      user.value = response.user
      return response
    } finally {
      loading.value = false
    }
  }

  async function register(input: RegisterInput): Promise<UserVO> {
    return marketApi.register(input)
  }

  function logout(): void {
    token.value = null
    user.value = null
    clearStoredToken()
  }

  async function restore(): Promise<void> {
    if (!token.value || user.value) {
      return
    }
    try {
      user.value = await marketApi.me()
    } catch (error) {
      if (error instanceof ApiError && error.isUnauthorized) {
        logout()
      }
    }
  }

  return {
    token,
    user,
    loading,
    isAuthenticated,
    isAdmin,
    login,
    register,
    logout,
    restore,
  }
})
