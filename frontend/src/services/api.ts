const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

export interface AuthUser {
  id: number
  email: string
  name: string
  city: string | null
  monthly_income: string | null
}

export interface Expense {
  id: number
  spent_on: string
  merchant: string
  category: string
  amount: string
  note: string | null
  source: 'manual' | 'csv'
  created_at: string
}

export interface Budget {
  id: number
  category: string
  monthly_limit: string
  spent: string
}

const TOKEN_KEY = 'globeintel.access_token'
const USER_KEY = 'globeintel.user'

export function getAccessToken(): string | null {
  return typeof window === 'undefined' ? null : window.localStorage.getItem(TOKEN_KEY)
}

export function setSession(token: string, user: AuthUser): void {
  window.localStorage.setItem(TOKEN_KEY, token)
  window.localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function getSessionUser(): AuthUser | null {
  const stored = window.localStorage.getItem(USER_KEY)
  if (!stored) return null
  try {
    return JSON.parse(stored) as AuthUser
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error
    window.localStorage.removeItem(USER_KEY)
    return null
  }
}

export function clearSession(): void {
  window.localStorage.removeItem(TOKEN_KEY)
  window.localStorage.removeItem(USER_KEY)
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const token = getAccessToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const response = await fetch(`${API_BASE_URL}/api/v1${path}`, { ...init, headers })
  if (!response.ok) {
    const text = await response.text()
    let message = text
    try {
      const payload = JSON.parse(text) as { detail?: unknown }
      if (typeof payload.detail === 'string') message = payload.detail
    } catch (error) {
      if (!(error instanceof SyntaxError)) throw error
    }
    throw new Error(message || `Request failed (${response.status}).`)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}
