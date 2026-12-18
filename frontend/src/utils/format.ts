import type { RecordingType } from '../types/models.ts'

export const TYPE_LABELS: Record<RecordingType, string> = {
  lecture: 'Lecture',
  meeting: 'Meeting',
  interview: 'Interview',
  seminar: 'Seminar',
  other: 'Other',
}

export function formatClock(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds))
  const hours = Math.floor(total / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  const remain = total % 60
  if (hours > 0) return `${hours}:${minutes.toString().padStart(2, '0')}:${remain.toString().padStart(2, '0')}`
  return `${minutes}:${remain.toString().padStart(2, '0')}`
}

export function formatDuration(seconds: number | null): string {
  if (seconds == null || Number.isNaN(seconds)) return 'Length unavailable'
  const total = Math.round(seconds)
  const hours = Math.floor(total / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  const remain = total % 60
  if (hours > 0) return `${hours}h ${minutes}m`
  if (minutes > 0) return `${minutes}m ${remain}s`
  return `${remain}s`
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  const units = ['KB', 'MB', 'GB']
  let value = bytes / 1024
  let index = 0
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024
    index += 1
  }
  return `${value.toFixed(value >= 10 ? 0 : 1)} ${units[index]}`
}

export function formatWhen(iso: string): string {
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(iso))
}

export function formatDay(isoDate: string): string {
  return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric' }).format(new Date(`${isoDate}T00:00:00`))
}

export function formatAudioLength(seconds: number): string {
  if (seconds <= 0) return '0 min'
  const hours = seconds / 3600
  if (hours < 1) return `${Math.max(1, Math.round(seconds / 60))} min`
  return `${hours.toFixed(1)} h`
}

export function firstName(fullName: string): string {
  const [name] = fullName.trim().split(/\s+/)
  return name || fullName
}
