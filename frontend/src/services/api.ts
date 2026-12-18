import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios'
import { notifySessionExpired, notifyTokens, tokenStorage } from './tokenStorage.ts'

interface RetryConfig extends InternalAxiosRequestConfig {
  _retry?: boolean
}

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8000',
})

api.interceptors.request.use((config) => {
  const token = tokenStorage.getAccess()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

let refreshing: Promise<string | null> | null = null

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetryConfig | undefined
    const url = original?.url ?? ''
    const isAuthCall = ['/auth/login', '/auth/register', '/auth/refresh'].some((path) => url.includes(path))
    if (error.response?.status === 401 && original && !original._retry && !isAuthCall) {
      original._retry = true
      const refresh = tokenStorage.getRefresh()
      if (!refresh) {
        notifySessionExpired()
        return Promise.reject(error)
      }
      try {
        if (!refreshing) {
          refreshing = axios
            .post(`${api.defaults.baseURL}/api/v1/auth/refresh`, { refresh_token: refresh })
            .then((response) => {
              const access = response.data.access_token as string
              const nextRefresh = response.data.refresh_token as string
              notifyTokens(access, nextRefresh)
              return access
            })
            .finally(() => {
              refreshing = null
            })
        }
        const access = await refreshing
        if (!access) {
          notifySessionExpired()
          return Promise.reject(error)
        }
        original.headers.Authorization = `Bearer ${access}`
        return api(original)
      } catch (refreshError) {
        notifySessionExpired()
        return Promise.reject(refreshError)
      }
    }
    return Promise.reject(error)
  },
)
