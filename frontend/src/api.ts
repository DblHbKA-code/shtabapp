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

/** Запрос с повтором после обновления токена; тело может быть JSON или FormData. */
async function request(path: string, method: string, body?: unknown, auth = true) {
  const doFetch = () => {
    const headers: Record<string, string> = {}
    const isForm = body instanceof FormData
    if (body !== undefined && !isForm) headers['Content-Type'] = 'application/json'
    if (auth && tokens.access) headers.Authorization = `Bearer ${tokens.access}`
    return fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
    })
  }
  let resp = await doFetch()
  if (resp.status === 401 && auth && (await refreshAccess())) {
    resp = await doFetch()
  }
  return resp
}

async function parseError(resp: Response): Promise<ApiError> {
  const text = await resp.text()
  let data: unknown = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = null
  }
  return new ApiError(resp.status, data)
}

/** Скачивает файл с API (например, выгрузку Excel) и отдаёт его браузеру. */
export async function apiDownload(path: string, filename: string): Promise<void> {
  const resp = await request(path, 'GET')
  if (!resp.ok) throw await parseError(resp)
  saveBlob(await resp.blob(), filename)
}

export function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

export async function api<T = unknown>(
  path: string,
  options: { method?: string; body?: unknown; auth?: boolean } = {},
): Promise<T> {
  const { method = 'GET', body, auth = true } = options
  const resp = await request(path, method, body, auth)
  if (!resp.ok) {
    if (resp.status === 401 && auth) tokens.clear()
    throw await parseError(resp)
  }
  const text = await resp.text()
  return (text ? JSON.parse(text) : null) as T
}
