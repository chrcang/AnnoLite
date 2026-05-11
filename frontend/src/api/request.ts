import axios, { type AxiosError } from 'axios'
import { clearStoredUser } from '../utils/auth'
import { ROUTES } from '../router'

export interface ApiResponse<T = unknown> {
  code: number
  data: T
  message: string
}

type UnauthorizedHandler = () => void

interface ApiErrorResponse {
  message?: string
}

let onUnauthorized: UnauthorizedHandler | null = null
let isRedirecting = false

export function setUnauthorizedHandler(handler: UnauthorizedHandler | null) {
  onUnauthorized = handler
}

/** In-memory CSRF token, set from login response to avoid cookie-based XSS risk. */
let _csrfToken: string | undefined

export function setCsrfToken(token: string | undefined) {
  _csrfToken = token
}

function getCsrfToken(): string | undefined {
  return _csrfToken
}

const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 30000,
  withCredentials: true,
})

// Add CSRF token to state-changing requests
request.interceptors.request.use((config) => {
  const method = config.method?.toUpperCase()
  if (method && ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const token = getCsrfToken()
    if (token) {
      config.headers['X-CSRF-Token'] = token
    }
  }
  return config
})

request.interceptors.response.use(
  (response) => {
    // Update in-memory CSRF token from server rotation
    const newCsrf = response.headers['x-csrf-token']
    if (newCsrf) {
      _csrfToken = newCsrf
    }

    const responseType = response.config.responseType
    if (responseType === 'blob' || responseType === 'arraybuffer') {
      return response.data
    }

    const data = response.data
    if (data.code !== 0) {
      return Promise.reject(new Error(data.message || '请求失败'))
    }
    return data.data
  },
  (error: AxiosError<ApiErrorResponse>) => {
    if (error.response?.status === 401 && !isRedirecting) {
      isRedirecting = true
      clearStoredUser()
      if (onUnauthorized) {
        onUnauthorized()
      } else {
        window.location.href = ROUTES.LOGIN_EXPIRED
      }
      setTimeout(() => { isRedirecting = false }, 1000)
    }
    const msg = error.response?.data?.message || error.message || '网络错误'
    error.displayMessage = msg
    return Promise.reject(error)
  }
)

export default request
