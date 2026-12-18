import type { PublicConfig, Recording, RecordingPage, RecordingType } from '../types/models.ts'
import { api } from './api.ts'

export async function fetchConfig() {
  const { data } = await api.get<PublicConfig>('/api/v1/config')
  return data
}

export async function fetchRecordings(params: {
  page: number
  pageSize?: number
  q?: string
  recordingType?: RecordingType | ''
}) {
  const { data } = await api.get<RecordingPage>('/api/v1/recordings', {
    params: {
      page: params.page,
      page_size: params.pageSize ?? 8,
      q: params.q || undefined,
      recording_type: params.recordingType || undefined,
    },
  })
  return data
}

export async function fetchRecording(id: string) {
  const { data } = await api.get<Recording>(`/api/v1/recordings/${id}`)
  return data
}

export async function uploadRecording(
  payload: {
    file: File
    title: string
    description: string
    recordingType: RecordingType
    consent: boolean
  },
  onProgress: (percent: number) => void,
) {
  const form = new FormData()
  form.append('file', payload.file)
  form.append('title', payload.title)
  form.append('description', payload.description)
  form.append('recording_type', payload.recordingType)
  form.append('consent', payload.consent ? 'true' : 'false')
  const { data } = await api.post<Recording>('/api/v1/recordings/upload', form, {
    timeout: 0,
    onUploadProgress: (event) => {
      if (!event.total) return
      onProgress(Math.round((event.loaded / event.total) * 100))
    },
  })
  return data
}

export async function importRecordingUrl(payload: {
  url: string
  title: string
  description: string
  recordingType: RecordingType
  consent: boolean
}) {
  const { data } = await api.post<Recording>('/api/v1/recordings/from-url', {
    url: payload.url,
    title: payload.title,
    description: payload.description || null,
    recording_type: payload.recordingType,
    consent: payload.consent,
  })
  return data
}

export async function updateRecording(
  id: string,
  payload: { title: string; description: string; recording_type: RecordingType },
) {
  const { data } = await api.patch<Recording>(`/api/v1/recordings/${id}`, {
    title: payload.title,
    description: payload.description,
    recording_type: payload.recording_type,
  })
  return data
}

export async function deleteRecording(id: string) {
  await api.delete(`/api/v1/recordings/${id}`)
}

export async function createMediaToken(id: string) {
  const { data } = await api.post<{ token: string; expires_in: number }>(`/api/v1/recordings/${id}/media-token`)
  return data
}

export function mediaUrl(id: string, token: string) {
  const base = api.defaults.baseURL ?? ''
  return `${base}/api/v1/recordings/${id}/media?access_token=${encodeURIComponent(token)}`
}
