import axios from 'axios'

export function getErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string' && detail.trim()) return detail
  }
  return fallback
}

export function readError(error: unknown, fallback: string): string {
  if (typeof error === 'string' && error.trim()) return error
  return getErrorMessage(error, fallback)
}
