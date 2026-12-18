export type RecordingType = 'lecture' | 'meeting' | 'interview' | 'seminar' | 'other'

export interface User {
  id: string
  email: string
  full_name: string
  created_at: string
}

export interface TokenPair {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface Recording {
  id: string
  title: string
  description: string | null
  recording_type: RecordingType
  source_type: string
  original_filename: string
  mime_type: string
  file_size_bytes: number
  duration_seconds: number | null
  consent_given: boolean
  status: string
  language: string | null
  created_at: string
  updated_at: string
}

export interface RecordingPage {
  items: Recording[]
  total: number
  page: number
  page_size: number
}

export interface TypeCount {
  recording_type: string
  count: number
}

export interface DayCount {
  date: string
  count: number
}

export interface ActivityItem {
  id: string
  message: string
  created_at: string
}

export interface DashboardStats {
  total_recordings: number
  total_audio_seconds: number
  total_summaries: number
  total_notes: number
  estimated_time_saved_seconds: number
  processing_count: number
  recordings_by_type: TypeCount[]
  uploads_by_day: DayCount[]
  recent_recordings: Recording[]
  recent_activity: ActivityItem[]
}

export interface PublicConfig {
  max_upload_bytes: number
  allowed_extensions: string[]
}
