import { useAppStore } from '@/stores/appStore'
import type { ApiResponse, TokenPair } from '@/types/api'

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export class ApiError extends Error {
  status: number
  code: string

  constructor(message: string, status: number, code = 'api_error') {
    super(message)
    this.status = status
    this.code = code
  }
}

let refreshPromise: Promise<string | null> | null = null

async function refreshAccessToken(): Promise<string | null> {
  const { refreshToken, setTokens, clearAuth } = useAppStore.getState()
  if (!refreshToken) return null

  if (!refreshPromise) {
    refreshPromise = (async () => {
      try {
        const res = await fetch(`${API_BASE}/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: refreshToken }),
        })
        if (!res.ok) {
          clearAuth()
          return null
        }
        const json = (await res.json()) as ApiResponse<TokenPair>
        setTokens(json.data.access_token, json.data.refresh_token)
        return json.data.access_token
      } catch {
        clearAuth()
        return null
      } finally {
        refreshPromise = null
      }
    })()
  }
  return refreshPromise
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  retryOnUnauthorized = true,
): Promise<T> {
  const { accessToken } = useAppStore.getState()
  const headers = new Headers(options.headers)

  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  if (accessToken) {
    headers.set('Authorization', `Bearer ${accessToken}`)
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })

  if (response.status === 401 && retryOnUnauthorized && useAppStore.getState().refreshToken) {
    const newAccess = await refreshAccessToken()
    if (newAccess) {
      return apiRequest<T>(path, options, false)
    }
  }

  const payload = await response.json().catch(() => null)
  if (!response.ok) {
    const message = payload?.error?.message || `Request failed with status ${response.status}`
    const code = payload?.error?.code || 'http_error'
    throw new ApiError(message, response.status, code)
  }

  return payload as T
}
