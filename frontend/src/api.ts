// Обёртка над fetch: JWT-токены, автообновление access-токена, ошибки API.

const ACCESS_KEY = 'shtab.access'
const REFRESH_KEY = 'shtab.refresh'

/** Событие на window: токены появились или удалены (вход, выход, истёкшая сессия). */
export const TOKENS_CHANGED = 'shtab:tokens-changed'

export const tokens = {
  get access() {
    return localStorage.getItem(ACCESS_KEY)
  },
  get refresh() {
    return localStorage.getItem(REFRESH_KEY)
  },
  set(access: string, refresh?: string) {
    const hadToken = Boolean(this.access)
    localStorage.setItem(ACCESS_KEY, access)
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh)
    if (!hadToken) window.dispatchEvent(new Event(TOKENS_CHANGED))
  },
  clear() {
    localStorage.removeItem(ACCESS_KEY)
    localStorage.removeItem(REFRESH_KEY)
    window.dispatchEvent(new Event(TOKENS_CHANGED))
  },
}

export class ApiError extends Error {
  status: number
  data: unknown

  constructor(status: number, data: unknown) {
    super(extractMessage(data) ?? `Ошибка ${status}`)
    this.status = status
    this.data = data
  }
}

/** Достаёт человекочитаемое сообщение из ответа DRF. */
function extractMessage(data: unknown): string | undefined {
  if (!data || typeof data !== 'object') return undefined
  const obj = data as Record<string, unknown>
  if (typeof obj.detail === 'string') return obj.detail
  for (const value of Object.values(obj)) {
    if (Array.isArray(value) && typeof value[0] === 'string') return value[0]
    if (typeof value === 'string') return value
  }
  return undefined
}

let refreshing: Promise<boolean> | null = null

async function refreshAccess(): Promise<boolean> {
  const refresh = tokens.refresh
  if (!refresh) return false
  // Несколько параллельных запросов используют одно обновление токена
  refreshing ??= fetch('/api/auth/token/refresh/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh }),
  })
    .then(async (resp) => {
      if (!resp.ok) return false
      const data = (await resp.json()) as { access: string; refresh?: string }
      tokens.set(data.access, data.refresh)
      return true
    })
    .catch(() => false)
    .finally(() => {
      refreshing = null
    })
  return refreshing
}

export async function api<T = unknown>(
  path: string,
  options: { method?: string; body?: unknown; auth?: boolean } = {},
): Promise<T> {
  const { method = 'GET', body, auth = true } = options

  const doFetch = () => {
    const headers: Record<string, string> = {}
    if (body !== undefined) headers['Content-Type'] = 'application/json'
    if (auth && tokens.access) headers.Authorization = `Bearer ${tokens.access}`
    return fetch(`/api${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  }

  let resp = await doFetch()
  if (resp.status === 401 && auth && (await refreshAccess())) {
    resp = await doFetch()
  }

  const text = await resp.text()
  const data = text ? JSON.parse(text) : null
  if (!resp.ok) {
    if (resp.status === 401 && auth) tokens.clear()
    throw new ApiError(resp.status, data)
  }
  return data as T
}
