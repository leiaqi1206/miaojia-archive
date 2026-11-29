export const TOKEN_KEY = 'miaojia-session-token'
const base = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

let onUnauthorized = () => {}

export function setUnauthorizedHandler(handler: () => void) {
  onUnauthorized = handler
}

export function readToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function writeToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

export function errorText(error: unknown, fallback: string) {
  return error instanceof ApiError ? error.message : fallback
}

export async function api<T>(path: string, options: { method?: string; body?: unknown; auth?: boolean } = {}): Promise<T> {
  const headers = new Headers()
  headers.set('Accept', 'application/json')
  const token = options.auth === false ? null : readToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  let body: string | undefined
  if (options.body !== undefined) {
    headers.set('Content-Type', 'application/json')
    body = JSON.stringify(options.body)
  }
  let response: Response
  try {
    response = await fetch(`${base}${path}`, { method: options.method ?? (body ? 'POST' : 'GET'), headers, body })
  } catch {
    throw new ApiError(0, '网络没有连上，请稍后再试。你填写的内容还在。')
  }
  if (response.status === 204) return undefined as T
  if (!response.ok) {
    let detail = '操作没有完成，请稍后再试。'
    try {
      const data = await response.json() as { detail?: unknown }
      if (typeof data.detail === 'string' && data.detail) detail = data.detail
    } catch {
      detail = '操作没有完成，请稍后再试。'
    }
    if (response.status === 401 && token) onUnauthorized()
    throw new ApiError(response.status, detail)
  }
  return await response.json() as T
}
