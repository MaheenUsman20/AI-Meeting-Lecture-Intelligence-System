import CloudUploadOutlinedIcon from '@mui/icons-material/CloudUploadOutlined'
import { Alert, Box, Button, Checkbox, FormControlLabel, LinearProgress, MenuItem, Paper, Stack, TextField, Typography } from '@mui/material'
import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { PageHeader } from '../components/feedback/PageHeader.tsx'
import { useSnackbar } from '../components/feedback/useSnackbar.ts'
import { fetchConfig, importRecordingUrl, uploadRecording } from '../services/recordingsApi.ts'
import type { RecordingType } from '../types/models.ts'
import { getErrorMessage } from '../utils/errors.ts'
import { formatBytes } from '../utils/format.ts'

const fallbackMax = 524288000
const extensions = ['.mp3', '.wav', '.m4a', '.mp4', '.mov', '.webm']

export function UploadPage() {
  const navigate = useNavigate()
  const notify = useSnackbar()
  const [mode, setMode] = useState<'file' | 'url'>('file')
  const [file, setFile] = useState<File | null>(null)
  const [url, setUrl] = useState('')
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [recordingType, setRecordingType] = useState<RecordingType>('lecture')
  const [consent, setConsent] = useState(false)
  const [dragOver, setDragOver] = useState(false)
  const [progress, setProgress] = useState<number | null>(null)
  const [error, setError] = useState('')
  const [maxBytes, setMaxBytes] = useState(fallbackMax)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    fetchConfig()
      .then((config) => setMaxBytes(config.max_upload_bytes))
      .catch(() => setMaxBytes(fallbackMax))
  }, [])

  function takeFile(next: File | null) {
    setError('')
    if (!next) {
      setFile(null)
      return
    }
    const extension = next.name.slice(next.name.lastIndexOf('.')).toLowerCase()
    if (!extensions.includes(extension)) {
      setError('Choose an mp3, wav, m4a, mp4, mov, or webm file.')
      return
    }
    if (next.size > maxBytes) {
      setError(`That file is larger than ${formatBytes(maxBytes)}.`)
      return
    }
    setFile(next)
    if (!title) setTitle(next.name.replace(/\.[^.]+$/, ''))
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (!consent) {
      setError('Confirm that you have the right to store this recording.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const recording =
        mode === 'file'
          ? await uploadRecording(
              { file: file as File, title, description, recordingType, consent },
              setProgress,
            )
          : await importRecordingUrl({ url, title, description, recordingType, consent })
      notify('Recording saved to your library.')
      navigate(`/app/recordings/${recording.id}`)
    } catch (err) {
      setError(getErrorMessage(err, 'The recording could not be saved.'))
      setProgress(null)
    } finally {
      setLoading(false)
    }
  }

  const ready = consent && title.trim() && (mode === 'file' ? Boolean(file) : url.trim().length > 0)

  return (
    <Box>
      <PageHeader
        eyebrow="Upload"
        title="Add a recording"
        subtitle="Files stay on your account. A direct media link is accepted. Links to YouTube, Vimeo, Drive, and similar players are not."
      />
      <Box component="form" onSubmit={onSubmit} sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 2 }}>
        <Stack spacing={2}>
          <Stack direction="row" spacing={1}>
            <Button variant={mode === 'file' ? 'contained' : 'outlined'} onClick={() => setMode('file')}>
              File
            </Button>
            <Button variant={mode === 'url' ? 'contained' : 'outlined'} onClick={() => setMode('url')}>
              Direct link
            </Button>
          </Stack>
          {mode === 'file' ? (
            <Paper
              onDragOver={(event) => {
                event.preventDefault()
                setDragOver(true)
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(event) => {
                event.preventDefault()
                setDragOver(false)
                takeFile(event.dataTransfer.files[0] ?? null)
              }}
              sx={{
                p: 4,
                border: '1.5px dashed',
                borderColor: dragOver ? 'secondary.main' : 'divider',
                bgcolor: dragOver ? 'action.hover' : 'background.paper',
                textAlign: 'center',
              }}
            >
              <CloudUploadOutlinedIcon color="primary" />
              <Typography sx={{ mt: 1, fontWeight: 600 }}>{file ? file.name : 'Drop a file here'}</Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                {file ? formatBytes(file.size) : `Up to ${formatBytes(maxBytes)}. MP3, WAV, M4A, MP4, MOV, WEBM.`}
              </Typography>
              <Button component="label" sx={{ mt: 2 }} variant="outlined">
                Browse
                <input
                  hidden
                  type="file"
                  accept=".mp3,.wav,.m4a,.mp4,.mov,.webm,audio/*,video/*"
                  onChange={(event) => takeFile(event.target.files?.[0] ?? null)}
                />
              </Button>
            </Paper>
          ) : (
            <TextField
              label="Direct file URL"
              value={url}
              onChange={(event) => setUrl(event.target.value)}
              placeholder="https://example.com/lecture.mp3"
              helperText="The link must point at the file itself, not a watch page."
              required
            />
          )}
          {progress != null ? <LinearProgress variant="determinate" value={progress} /> : null}
        </Stack>
        <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
          <Stack spacing={2}>
            {error ? <Alert severity="error">{error}</Alert> : null}
            <TextField label="Title" value={title} onChange={(event) => setTitle(event.target.value)} required />
            <TextField label="Description" value={description} onChange={(event) => setDescription(event.target.value)} multiline minRows={3} />
            <TextField select label="Recording type" value={recordingType} onChange={(event) => setRecordingType(event.target.value as RecordingType)}>
              <MenuItem value="lecture">Lecture</MenuItem>
              <MenuItem value="meeting">Meeting</MenuItem>
              <MenuItem value="interview">Interview</MenuItem>
              <MenuItem value="seminar">Seminar</MenuItem>
              <MenuItem value="other">Other</MenuItem>
            </TextField>
            <FormControlLabel
              control={<Checkbox checked={consent} onChange={(event) => setConsent(event.target.checked)} />}
              label="I have the right to store this recording, including other people's voices, and I consent to it being kept on my account."
            />
            <Button type="submit" variant="contained" size="large" disabled={!ready || loading}>
              {loading ? 'Saving…' : 'Save recording'}
            </Button>
          </Stack>
        </Paper>
      </Box>
    </Box>
  )
}
