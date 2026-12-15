import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { ApiError } from '@/services/http'
import { marketApi } from '@/services/market'
import { clearStoredToken, getStoredToken, setStoredToken } from '@/services/token'
import { useAuthStore } from '@/stores/auth'
import type { LoginResponse, UserVO } from '@/types/api'

const user: UserVO = {
  id: 1,
  username: 'demo_user',
  nickname: '演示同学',
  role: 'USER',
  createdAt: '2026-12-15T10:00:00',
}

const loginResponse: LoginResponse = {
  token: 'jwt-token',
  tokenType: 'Bearer',
  expiresIn: 7200,
  user,
}

describe('auth store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    clearStoredToken()
    vi.restoreAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
    clearStoredToken()
  })

  it('stores the token and user after login', async () => {
    const loginSpy = vi.spyOn(marketApi, 'login').mockResolvedValue(loginResponse)
    const store = useAuthStore()

    await store.login({ username: 'demo_user', password: 'secret123' })

    expect(loginSpy).toHaveBeenCalledWith({ username: 'demo_user', password: 'secret123' })
    expect(store.token).toBe('jwt-token')
    expect(store.user).toEqual(user)
    expect(store.isAuthenticated).toBe(true)
    expect(getStoredToken()).toBe('jwt-token')
  })

  it('does not persist anything when login is rejected', async () => {
    vi.spyOn(marketApi, 'login').mockRejectedValue(new ApiError(40100, '用户名或密码错误', 401))
    const store = useAuthStore()

    await expect(store.login({ username: 'demo_user', password: 'wrong-pass' })).rejects.toThrow(
      '用户名或密码错误',
    )

    expect(store.token).toBeNull()
    expect(store.user).toBeNull()
    expect(getStoredToken()).toBeNull()
  })

  it('clears both the in-memory and stored token on logout', async () => {
    vi.spyOn(marketApi, 'login').mockResolvedValue(loginResponse)
    const store = useAuthStore()
    await store.login({ username: 'demo_user', password: 'secret123' })

    store.logout()

    expect(store.token).toBeNull()
    expect(store.user).toBeNull()
    expect(store.isAuthenticated).toBe(false)
    expect(getStoredToken()).toBeNull()
  })

  it('restores the user from /me and logs out on an expired token', async () => {
    setStoredToken('expired-token')
    const meSpy = vi
      .spyOn(marketApi, 'me')
      .mockRejectedValue(new ApiError(40100, '登录已过期', 401))
    const store = useAuthStore()

    await store.restore()

    expect(meSpy).toHaveBeenCalledOnce()
    expect(store.token).toBeNull()
    expect(store.isAuthenticated).toBe(false)
    expect(getStoredToken()).toBeNull()
  })

  it('does not call /me when there is no token', async () => {
    const meSpy = vi.spyOn(marketApi, 'me')
    const store = useAuthStore()

    await store.restore()

    expect(meSpy).not.toHaveBeenCalled()
    expect(store.isAuthenticated).toBe(false)
  })
})
