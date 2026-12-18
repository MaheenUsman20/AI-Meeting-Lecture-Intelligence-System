import { api } from './api.ts'

export interface ProcessingJob {
  id: string
  recording_id: string
  status: string
  stage: string | null
  progress: number
  error_message: string | null
}

export interface TranscriptSegment {
  id: string
  sequence: number
  start_seconds: number
  end_seconds: number
  text: string
  confidence: number | null
  topic_label: string | null
  discourse_label: string | null
  speaker_name: string | null
}

export interface Speaker {
  id: string
  label: string
  display_name: string
}

export interface Chapter {
  id: string
  sequence: number
  title: string
  topic_label: string
  start_seconds: number
  end_seconds: number
  summary_text: string
}

export interface Summary {
  id: string
  kind: string
  content: string
  edited: boolean
  updated_at: string
}

export interface ActionItem {
  id: string
  task: string
  assignee: string | null
  deadline_text: string | null
  status: string
  confidence: number
  source_text: string
}

export interface StudyNote {
  id: string
  heading: string
  content: string
  kind: string
  start_seconds: number | null
}

export interface StudyQuestion {
  id: string
  kind: string
  prompt: string
  choices: string[] | null
  answer: string | null
  source_text: string
  start_seconds: number | null
}

export interface Flashcard {
  id: string
  front: string
  back: string
  source_text: string
}

export interface SearchHit {
  recording_id: string
  recording_title: string
  recording_type: string
  segment_id: string
  start_seconds: number
  end_seconds: number
  text: string
  speaker: string | null
  score: number | null
}

export interface Citation {
  segment_id: string
  recording_id: string
  start_seconds: number
  text: string
  score: number | null
}

export interface AskResult {
  conversation_id: string
  answer: string
  citations: Citation[]
}

export interface ChatMessage {
  id: string
  role: string
  content: string
  citations: Citation[]
  created_at: string
}

export interface TrainedModel {
  name: string
  version: string
  accuracy: number | null
  precision: number | null
  recall: number | null
  f1: number | null
  train_size: number | null
  holdout_size: number | null
}

export async function fetchJob(recordingId: string) {
  const { data } = await api.get<ProcessingJob>(`/api/v1/recordings/${recordingId}/job`)
  return data
}

export async function startProcessing(recordingId: string) {
  const { data } = await api.post<ProcessingJob>(`/api/v1/recordings/${recordingId}/process`, null, { timeout: 0 })
  return data
}

export async function fetchTranscript(recordingId: string) {
  const { data } = await api.get<TranscriptSegment[]>(`/api/v1/recordings/${recordingId}/transcript`)
  return data
}

export async function fetchChapters(recordingId: string) {
  const { data } = await api.get<Chapter[]>(`/api/v1/recordings/${recordingId}/chapters`)
  return data
}

export async function fetchSummaries(recordingId: string) {
  const { data } = await api.get<Summary[]>(`/api/v1/recordings/${recordingId}/summaries`)
  return data
}

export async function saveSummary(summaryId: string, content: string) {
  const { data } = await api.patch<Summary>(`/api/v1/summaries/${summaryId}`, { content })
  return data
}

export async function regenerateSummaries(recordingId: string) {
  const { data } = await api.post<Summary[]>(`/api/v1/recordings/${recordingId}/summaries/regenerate`)
  return data
}

export async function fetchNotes(recordingId: string) {
  const { data } = await api.get<StudyNote[]>(`/api/v1/recordings/${recordingId}/notes`)
  return data
}

export async function fetchQuestions(recordingId: string) {
  const { data } = await api.get<StudyQuestion[]>(`/api/v1/recordings/${recordingId}/questions`)
  return data
}

export async function fetchFlashcards(recordingId: string) {
  const { data } = await api.get<Flashcard[]>(`/api/v1/recordings/${recordingId}/flashcards`)
  return data
}

export async function fetchActions(recordingId: string) {
  const { data } = await api.get<ActionItem[]>(`/api/v1/recordings/${recordingId}/action-items`)
  return data
}

export async function saveAction(itemId: string, payload: Partial<Pick<ActionItem, 'task' | 'assignee' | 'deadline_text' | 'status'>>) {
  const { data } = await api.patch<ActionItem>(`/api/v1/action-items/${itemId}`, payload)
  return data
}

export async function fetchSpeakers(recordingId: string) {
  const { data } = await api.get<Speaker[]>(`/api/v1/recordings/${recordingId}/speakers`)
  return data
}

export async function renameSpeaker(speakerId: string, displayName: string) {
  const { data } = await api.patch<Speaker>(`/api/v1/speakers/${speakerId}`, { display_name: displayName })
  return data
}

export async function searchKnowledge(params: { q: string; mode: 'keyword' | 'semantic'; recordingType?: string }) {
  const { data } = await api.get<SearchHit[]>('/api/v1/search', {
    params: { q: params.q, mode: params.mode, recording_type: params.recordingType || undefined },
  })
  return data
}

export async function askRecording(payload: { recordingId: string; question: string; conversationId?: string }) {
  const { data } = await api.post<AskResult>(
    '/api/v1/ask',
    {
      recording_id: payload.recordingId,
      question: payload.question,
      conversation_id: payload.conversationId,
    },
    { timeout: 0 },
  )
  return data
}

export async function fetchMessages(recordingId: string) {
  const { data } = await api.get<ChatMessage[]>(`/api/v1/recordings/${recordingId}/messages`)
  return data
}

export async function fetchModels() {
  const { data } = await api.get<TrainedModel[]>('/api/v1/models')
  return data
}

export async function downloadExport(recordingId: string, format: 'txt' | 'pdf' | 'csv', kind = 'transcript') {
  const response = await api.get<Blob>(`/api/v1/recordings/${recordingId}/export`, {
    params: { format, kind },
    responseType: 'blob',
  })
  const url = URL.createObjectURL(response.data)
  const link = document.createElement('a')
  link.href = url
  link.download = `mindscribe-${kind}.${format}`
  link.click()
  URL.revokeObjectURL(url)
}
