export const TOKEN_KEY = 'campus_market_token'
export const AUTH_EXPIRED_EVENT = 'campus-auth-expired'

function storage(): Storage | null {
  try {
    return typeof window !== 'undefined' ? window.localStorage : null
  } catch {
    return null
  }
}

export function getStoredToken(): string | null {
  try {
    return storage()?.getItem(TOKEN_KEY) ?? null
  } catch {
    return null
  }
}

export function setStoredToken(token: string): void {
  try {
    storage()?.setItem(TOKEN_KEY, token)
  } catch {
    // A blocked storage should not break the in-memory login flow.
  }
}

export function clearStoredToken(): void {
  try {
    storage()?.removeItem(TOKEN_KEY)
  } catch {
    // Ignore storage errors while logging out.
  }
}
