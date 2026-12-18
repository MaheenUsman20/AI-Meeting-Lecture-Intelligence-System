import DeleteOutlinedIcon from '@mui/icons-material/DeleteOutlined'
import EditOutlinedIcon from '@mui/icons-material/EditOutlined'
import PlayArrowOutlinedIcon from '@mui/icons-material/PlayArrowOutlined'
import {
  Alert,
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Paper,
  Skeleton,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material'
import { useEffect, useState } from 'react'
import { Link as RouterLink, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { useSnackbar } from '../components/feedback/useSnackbar.ts'
import { RecordingPlayer } from '../components/recordings/RecordingPlayer.tsx'
import { WorkspacePanels } from '../components/recordings/WorkspacePanels.tsx'
import { StatusChip, TypeChip } from '../components/recordings/StatusChip.tsx'
import { fetchJob, startProcessing, type ProcessingJob } from '../services/intelligenceApi.ts'
import { createMediaToken, deleteRecording, fetchRecording, mediaUrl, updateRecording } from '../services/recordingsApi.ts'
import type { Recording, RecordingType } from '../types/models.ts'
import { getErrorMessage } from '../utils/errors.ts'
import { formatBytes, formatDuration, formatWhen } from '../utils/format.ts'

const tabs = ['Overview', 'Transcript', 'Chapters', 'Summary', 'Study notes', 'Questions', 'Action items', 'Ask AI']

const stages = [
  ['extracting audio', 'Extract audio'],
  ['transcribing', 'Transcribe'],
  ['identifying speakers', 'Identify speakers'],
  ['segmenting topics', 'Segment topics'],
  ['generating summary', 'Summarize'],
  ['extracting information', 'Extract information'],
  ['indexing', 'Index for search'],
] as const

export function RecordingDetailPage() {
  const { id = '' } = useParams()
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const notify = useSnackbar()
  const [recording, setRecording] = useState<Recording | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState(0)
  const [src, setSrc] = useState('')
  const [editing, setEditing] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [recordingType, setRecordingType] = useState<RecordingType>('lecture')
  const [saving, setSaving] = useState(false)
  const [job, setJob] = useState<ProcessingJob | null>(null)
  const [processing, setProcessing] = useState(false)
  const queryTime = Number(params.get('t'))
  const [seekTo, setSeekTo] = useState<{ time: number; nonce: number } | null>(
    Number.isFinite(queryTime) ? { time: queryTime, nonce: 1 } : null,
  )

  const [seenId, setSeenId] = useState(id)
  if (id !== seenId) {
    setSeenId(id)
    setLoading(true)
    setRecording(null)
    setSrc('')
    setError('')
  }

  useEffect(() => {
    let active = true
    fetchRecording(id)
      .then(async (data) => {
        if (!active) return
        setRecording(data)
        setTitle(data.title)
        setDescription(data.description ?? '')
        setRecordingType(data.recording_type)
        const token = await createMediaToken(id)
        if (active) setSrc(mediaUrl(id, token.token))
      })
      .catch((err: unknown) => {
        if (active) setError(getErrorMessage(err, 'Could not open this recording.'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [id])

  const recordingStatus = recording?.status
  useEffect(() => {
    if (!recordingStatus) return
    let active = true
    const pull = () => {
      fetchJob(id)
        .then((data) => {
          if (!active) return
          setJob(data)
          if ((data.status === 'completed' || data.status === 'failed') && recordingStatus === 'processing') {
            fetchRecording(id)
              .then((row) => {
                if (active) setRecording(row)
              })
              .catch(() => undefined)
          }
        })
        .catch(() => undefined)
    }
    pull()
    if (recordingStatus !== 'processing') return
    const timer = window.setInterval(pull, 2000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [id, recordingStatus])

  async function process() {
    setProcessing(true)
    try {
      const started = await startProcessing(id)
      setJob(started)
      const fresh = await fetchRecording(id)
      setRecording(fresh)
      notify(started.status === 'completed' ? 'Processing finished.' : 'Processing started. You can leave this page and come back.')
    } catch (err) {
      notify(getErrorMessage(err, 'Could not process this recording.'), 'error')
      const fresh = await fetchRecording(id).catch(() => null)
      if (fresh) setRecording(fresh)
    } finally {
      setProcessing(false)
    }
  }

  async function saveEdits() {
    setSaving(true)
    try {
      const updated = await updateRecording(id, { title, description, recording_type: recordingType })
      setRecording(updated)
      setEditing(false)
      notify('Recording details saved.')
    } catch (err) {
      notify(getErrorMessage(err, 'Could not save changes.'), 'error')
    } finally {
      setSaving(false)
    }
  }

  async function remove() {
    setSaving(true)
    try {
      await deleteRecording(id)
      notify('Recording deleted.')
      navigate('/app/recordings')
    } catch (err) {
      notify(getErrorMessage(err, 'Could not delete the recording.'), 'error')
      setSaving(false)
    }
  }

  if (loading) return <Skeleton variant="rounded" height={360} />
  if (error || !recording) return <Alert severity="error">{error || 'Recording not found.'}</Alert>

  return (
    <Stack spacing={2.5}>
      <Button component={RouterLink} to="/app/recordings" sx={{ alignSelf: 'flex-start', px: 0 }}>
        Back to library
      </Button>
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ justifyContent: 'space-between' }}>
        <Box>
          <Typography variant="h4" component="h1">
            {recording.title}
          </Typography>
          <Stack direction="row" spacing={1} sx={{ mt: 1.25, flexWrap: 'wrap' }}>
            <TypeChip type={recording.recording_type} />
            <StatusChip status={recording.status} />
          </Stack>
        </Box>
        <Stack direction="row" spacing={1}>
          <Button
            startIcon={<PlayArrowOutlinedIcon />}
            variant="contained"
            onClick={() => void process()}
            disabled={processing || recording.status === 'processing'}
          >
            {recording.status === 'ready' ? 'Process again' : recording.status === 'failed' ? 'Retry' : 'Process'}
          </Button>
          <Button startIcon={<EditOutlinedIcon />} variant="outlined" onClick={() => setEditing(true)}>
            Edit
          </Button>
          <Button startIcon={<DeleteOutlinedIcon />} color="error" variant="outlined" onClick={() => setConfirmDelete(true)}>
            Delete
          </Button>
        </Stack>
      </Stack>

      {src ? (
        <RecordingPlayer src={src} mimeType={recording.mime_type} seekTo={seekTo} />
      ) : (
        <Alert severity="warning">The player could not be opened.</Alert>
      )}

      <Tabs value={tab} onChange={(_event, value: number) => setTab(value)} variant="scrollable" scrollButtons="auto">
        {tabs.map((label) => (
          <Tab key={label} label={label} />
        ))}
      </Tabs>

      {tab === 0 ? (
        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 2 }}>
          <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Typography variant="h6">Details</Typography>
            <Typography sx={{ mt: 1.5 }}>{recording.description || 'No description yet.'}</Typography>
            <Stack spacing={0.75} sx={{ mt: 2 }}>
              <Meta label="File" value={recording.original_filename} />
              <Meta label="Size" value={formatBytes(recording.file_size_bytes)} />
              <Meta label="Length" value={formatDuration(recording.duration_seconds)} />
              <Meta label="Added" value={formatWhen(recording.created_at)} />
              <Meta label="Source" value={recording.source_type === 'url' ? 'Direct link' : 'Upload'} />
              <Meta label="Consent" value={recording.consent_given ? 'Recorded' : 'Missing'} />
              <Meta label="Language" value={recording.language || 'Not detected yet'} />
            </Stack>
          </Paper>
          <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Typography variant="h6">Pipeline</Typography>
            {job?.error_message ? (
              <Alert severity="error" sx={{ mt: 1.5 }}>
                {job.error_message}
              </Alert>
            ) : (
              <Alert severity={recording.status === 'ready' ? 'success' : 'info'} sx={{ mt: 1.5 }}>
                {recording.status === 'ready'
                  ? 'Processing finished. Open the other tabs for the transcript and notes.'
                  : recording.status === 'processing'
                    ? `Working on ${job?.stage || 'the recording'}${job ? ` · ${job.progress}%` : ''}.`
                    : 'The file is stored. Process it to create the transcript, chapters, and notes.'}
              </Alert>
            )}
            <Stack spacing={1} sx={{ mt: 2 }}>
              {stages.map(([key, label], index) => (
                <Stack key={key} direction="row" sx={{ justifyContent: 'space-between', gap: 2 }}>
                  <Typography>{label}</Typography>
                  <Typography variant="body2" color="text.secondary">
                    {stageLabel(index, job)}
                  </Typography>
                </Stack>
              ))}
            </Stack>
          </Paper>
        </Box>
      ) : (
        <WorkspacePanels
          recordingId={recording.id}
          tab={tab}
          ready={recording.status === 'ready'}
          onSeek={(time) => setSeekTo({ time, nonce: Date.now() })}
        />
      )}

      <Dialog open={editing} onClose={() => setEditing(false)} fullWidth>
        <DialogTitle>Edit recording</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ pt: 1 }}>
            <TextField label="Title" value={title} onChange={(event) => setTitle(event.target.value)} />
            <TextField label="Description" value={description} onChange={(event) => setDescription(event.target.value)} multiline minRows={3} />
            <TextField select label="Type" value={recordingType} onChange={(event) => setRecordingType(event.target.value as RecordingType)}>
              <MenuItem value="lecture">Lecture</MenuItem>
              <MenuItem value="meeting">Meeting</MenuItem>
              <MenuItem value="interview">Interview</MenuItem>
              <MenuItem value="seminar">Seminar</MenuItem>
              <MenuItem value="other">Other</MenuItem>
            </TextField>
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditing(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => void saveEdits()} disabled={saving || !title.trim()}>
            Save
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={confirmDelete} onClose={() => setConfirmDelete(false)}>
        <DialogTitle>Delete this recording?</DialogTitle>
        <DialogContent>
          <Typography>The file is removed from your account. This cannot be undone.</Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirmDelete(false)}>Cancel</Button>
          <Button color="error" variant="contained" onClick={() => void remove()} disabled={saving}>
            Delete
          </Button>
        </DialogActions>
      </Dialog>
    </Stack>
  )
}

function stageLabel(index: number, job: ProcessingJob | null): string {
  if (!job || job.status === 'not_started') return 'Not started'
  if (job.status === 'completed') return 'Done'
  if (job.status === 'failed') {
    const failedAt = stages.findIndex(([stage]) => stage === job.stage)
    if (failedAt === index) return 'Failed'
    if (failedAt > index) return 'Done'
    return 'Not reached'
  }
  const current = stages.findIndex(([stage]) => stage === (job.stage || job.status))
  if (current === -1 && job.status === 'pending') return index === 0 ? 'Queued' : 'Waiting'
  if (index < current) return 'Done'
  if (index === current) return 'Running'
  return 'Waiting'
}

function Meta({ label, value }: { label: string; value: string }) {
  return (
    <Stack direction="row" sx={{ justifyContent: 'space-between', gap: 2 }}>
      <Typography color="text.secondary">{label}</Typography>
      <Typography sx={{ textAlign: 'right' }}>{value}</Typography>
    </Stack>
  )
}
