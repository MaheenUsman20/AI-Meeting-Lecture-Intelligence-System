import { Chip } from '@mui/material'
import { TYPE_LABELS } from '../../utils/format.ts'
import type { RecordingType } from '../../types/models.ts'

const statusLabel: Record<string, string> = {
  uploaded: 'Uploaded',
  processing: 'Processing',
  ready: 'Ready',
  failed: 'Failed',
}

export function TypeChip({ type }: { type: RecordingType }) {
  return <Chip size="small" label={TYPE_LABELS[type]} variant="outlined" />
}

export function StatusChip({ status }: { status: string }) {
  const color = status === 'ready' ? 'success' : status === 'failed' ? 'error' : status === 'processing' ? 'warning' : 'default'
  return <Chip size="small" color={color} label={statusLabel[status] ?? status} />
}
