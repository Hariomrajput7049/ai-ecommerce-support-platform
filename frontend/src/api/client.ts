import { ApiError } from '../types'

const TOKEN_KEY = 'auth_token'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY)
}

export class ApiException extends Error {
  code: string
  status: number

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = 'ApiException'
    this.status = status
    this.code = code
  }
}

export async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = getToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  }

  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  // Support VITE_API_BASE_URL if set, else relative to current origin / proxy
  const baseUrl = import.meta.env.VITE_API_BASE_URL || ''
  const url = `${baseUrl}${endpoint}`

  let response: Response
  try {
    response = await fetch(url, { ...options, headers })
  } catch (err: any) {
    throw new ApiException(0, 'NETWORK_ERROR', 'Network connection failed. Please check your internet or server status.')
  }

  if (response.status === 204) {
    return {} as T
  }

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    let code = 'ERROR'
    let message = 'An unexpected error occurred.'

    if (data && data.error) {
      code = data.error.code || code
      message = data.error.message || message
    } else if (data && data.detail) {
      if (typeof data.detail === 'string') {
        message = data.detail
      } else if (typeof data.detail === 'object') {
        message = data.detail.message || JSON.stringify(data.detail)
        code = data.detail.code || code
      }
    } else if (!data && response.status >= 500) {
      code = 'BACKEND_UNREACHABLE'
      message = `Backend server returned HTTP ${response.status}. Make sure FastAPI is running on port 8000.`
    }

    if (response.status === 401) {
      clearToken()
    }

    throw new ApiException(response.status, code, message)
  }

  return data as T
}
