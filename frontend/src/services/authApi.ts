import type { TokenPair, User } from '../types/models.ts'
import { api } from './api.ts'

export async function registerAccount(body: { email: string; full_name: string; password: string }) {
  const { data } = await api.post<TokenPair>('/api/v1/auth/register', body)
  return data
}

export async function loginAccount(body: { email: string; password: string }) {
  const { data } = await api.post<TokenPair>('/api/v1/auth/login', body)
  return data
}

export async function logoutAccount(refreshToken: string | null) {
  await api.post('/api/v1/auth/logout', { refresh_token: refreshToken })
}

export async function fetchMe() {
  const { data } = await api.get<User>('/api/v1/auth/me')
  return data
}

export async function requestPasswordReset(email: string) {
  const { data } = await api.post<{ detail: string }>('/api/v1/auth/forgot-password', { email })
  return data
}

export async function resetPassword(token: string, password: string) {
  const { data } = await api.post<{ detail: string }>('/api/v1/auth/reset-password', { token, password })
  return data
}

export async function updateProfile(fullName: string) {
  const { data } = await api.patch<User>('/api/v1/users/me', { full_name: fullName })
  return data
}

export async function changePassword(currentPassword: string, newPassword: string) {
  const { data } = await api.post<{ detail: string }>('/api/v1/users/me/change-password', {
    current_password: currentPassword,
    new_password: newPassword,
  })
  return data
}
