import { auth } from './auth'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/+$/, '')

export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : 'Ошибка запроса')
    this.status = status
    this.detail = detail
  }
}

// Что делать, если сервер сказал «токен недействителен» (задаётся в main.js)
let unauthorizedHandler = null
export function setUnauthorizedHandler(fn) {
  unauthorizedHandler = fn
}

function buildQuery(params = {}) {
  const qs = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (Array.isArray(value)) {
      value.forEach((v) => qs.append(key, v))
    } else if (value !== undefined && value !== null && value !== '') {
      qs.set(key, value)
    }
  }
  const s = qs.toString()
  return s ? `?${s}` : ''
}

// timeout (в миллисекундах): если сервер не ответил за это время, запрос прерывается
// и мы бросаем ApiError со статусом 504, как будто таймаут сработал на сервере.
export async function api(
  path,
  { method = 'GET', params, body, form, skipAuthRedirect = false, timeout = 0 } = {},
) {
  const hadToken = !!auth.token
  const headers = {}
  if (auth.token) headers.Authorization = `Bearer ${auth.token}`

  let requestBody
  if (form !== undefined) {
    // Форма (нужна только для логина): поля через &, как в адресной строке
    headers['Content-Type'] = 'application/x-www-form-urlencoded'
    requestBody = new URLSearchParams(form).toString()
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    requestBody = JSON.stringify(body)
  }

  // Если задан timeout, по его истечении запрос отменяется
  const controller = timeout ? new AbortController() : null
  const timerId = controller ? setTimeout(() => controller.abort(), timeout) : null

  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}${buildQuery(params)}`, {
      method,
      headers,
      body: requestBody,
      signal: controller ? controller.signal : undefined,
    })
  } catch (e) {
    if (e && e.name === 'AbortError') throw new ApiError(504, null)
    throw e
  } finally {
    clearTimeout(timerId)
  }

  if (!response.ok) {
    if (
      response.status === 401 &&
      hadToken &&
      !skipAuthRedirect &&
      path !== '/auth/login' &&
      unauthorizedHandler
    ) {
      unauthorizedHandler()
    }
    let detail = null
    try {
      detail = (await response.json()).detail
    } catch {
      /* пустое тело ответа */
    }
    throw new ApiError(response.status, detail)
  }
  if (response.status === 204) return null
  return response.json()
}