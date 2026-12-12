import type { TokenRefreshResponse } from '@/types/api'

export const ACCESS_TOKEN_KEY = 'clipnote_access_token'
export const REFRESH_TOKEN_KEY = 'clipnote_refresh_token'

const AUTH_SKIP_REFRESH_PATHS = new Set([
  '/auth/login',
  '/auth/register',
  '/auth/token',
  '/auth/refresh',
  '/auth/logout',
])

export class ApiError extends Error {
  status: number
  detail: string

  constructor(status: number, detail: string) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

export function getApiBaseUrl(): string {
  const raw = import.meta.env.VITE_API_BASE_URL?.trim() || 'http://127.0.0.1:8000'
  return raw.replace(/\/+$/, '')
}

export function getStoredAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY)
}

export function getStoredRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY)
}

export function setStoredTokens(accessToken: string, refreshToken?: string | null): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, accessToken)
  if (typeof refreshToken === 'string' && refreshToken.length > 0) {
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken)
  }
}

export function clearStoredTokens(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
}

let onSessionInvalidated: (() => void) | null = null

export function registerSessionInvalidatedHandler(handler: () => void): void {
  onSessionInvalidated = handler
}

function normalizePath(path: string): string {
  const withoutQuery = path.split('?')[0] ?? path
  return withoutQuery.startsWith('/') ? withoutQuery : `/${withoutQuery}`
}

async function extractErrorDetail(response: Response): Promise<string> {
  const fallback = `Request failed with status ${response.status}`
  try {
    const contentType = response.headers.get('content-type') || ''
    if (!contentType.includes('application/json')) {
      const text = await response.text()
      return text.trim() || fallback
    }
    const body = (await response.json()) as {
      detail?: string | Array<{ loc?: Array<string | number>; msg?: string }>
      message?: string
    }
    if (typeof body.detail === 'string' && body.detail.trim()) {
      return body.detail
    }
    if (Array.isArray(body.detail) && body.detail.length > 0) {
      return body.detail
        .map((item) => {
          const field = Array.isArray(item.loc) ? item.loc.slice(1).join('.') : ''
          const msg = item.msg || 'Invalid value'
          return field ? `${field}: ${msg}` : msg
        })
        .join('; ')
    }
    if (typeof body.message === 'string' && body.message.trim()) {
      return body.message
    }
    return fallback
  } catch {
    return fallback
  }
}

let inflightRefresh: Promise<string | null> | null = null

export async function refreshAccessTokenSingleFlight(): Promise<string | null> {
  if (inflightRefresh) {
    return inflightRefresh
  }

  const refreshToken = getStoredRefreshToken()
  if (!refreshToken) {
    return null
  }

  inflightRefresh = (async () => {
    try {
      const response = await fetch(`${getApiBaseUrl()}/auth/refresh`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: JSON.stringify({ refresh_token: refreshToken }),
      })

      if (!response.ok) {
        clearStoredTokens()
        onSessionInvalidated?.()
        return null
      }

      const data = (await response.json()) as TokenRefreshResponse
      if (!data.access_token) {
        clearStoredTokens()
        onSessionInvalidated?.()
        return null
      }

      setStoredTokens(data.access_token)
      return data.access_token
    } catch {
      return null
    } finally {
      inflightRefresh = null
    }
  })()

  return inflightRefresh
}

export interface ApiRequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  query?: Record<string, string | number | boolean | null | undefined>
  auth?: boolean
  skipRefreshRetry?: boolean
}

function buildUrl(
  path: string,
  query?: Record<string, string | number | boolean | null | undefined>,
): string {
  const normalized = normalizePath(path)
  const url = new URL(`${getApiBaseUrl()}${normalized}`)
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined && value !== null && value !== '') {
        url.searchParams.set(key, String(value))
      }
    }
  }
  return url.toString()
}

export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const {
    method = 'GET',
    body,
    query,
    auth = true,
    skipRefreshRetry = false,
  } = options

  const normalizedPath = normalizePath(path)
  const url = buildUrl(normalizedPath, query)

  const execute = async (tokenOverride?: string | null): Promise<Response> => {
    const headers: Record<string, string> = {
      Accept: 'application/json',
    }
    if (body !== undefined) {
      headers['Content-Type'] = 'application/json'
    }
    const token = tokenOverride !== undefined ? tokenOverride : auth ? getStoredAccessToken() : null
    if (auth && token) {
      headers.Authorization = `Bearer ${token}`
    }

    return fetch(url, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  }

  let response = await execute()

  const shouldAttemptRefresh =
    response.status === 401 &&
    auth &&
    !skipRefreshRetry &&
    !AUTH_SKIP_REFRESH_PATHS.has(normalizedPath) &&
    Boolean(getStoredRefreshToken())

  if (shouldAttemptRefresh) {
    const newToken = await refreshAccessTokenSingleFlight()
    if (newToken) {
      response = await execute(newToken)
    }
  }

  if (!response.ok) {
    const detail = await extractErrorDetail(response)
    throw new ApiError(response.status, detail)
  }

  if (response.status === 204) {
    return undefined as T
  }

  const text = await response.text()
  if (!text) {
    return undefined as T
  }

  return JSON.parse(text) as T
}
