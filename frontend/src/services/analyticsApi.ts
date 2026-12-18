import type { DashboardStats } from '../types/models.ts'
import { api } from './api.ts'

export async function fetchDashboard() {
  const { data } = await api.get<DashboardStats>('/api/v1/analytics/dashboard')
  return data
}
