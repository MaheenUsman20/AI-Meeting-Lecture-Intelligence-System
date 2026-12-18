import { Alert, Box, Button, MenuItem, Paper, Stack, TextField, Typography } from '@mui/material'
import { useEffect, useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { PageHeader } from '../components/feedback/PageHeader.tsx'
import { askRecording, fetchMessages, type ChatMessage } from '../services/intelligenceApi.ts'
import { fetchRecordings } from '../services/recordingsApi.ts'
import type { Recording } from '../types/models.ts'
import { getErrorMessage } from '../utils/errors.ts'
import { formatClock } from '../utils/format.ts'

export function AssistantPage() {
  const [recordings, setRecordings] = useState<Recording[]>([])
  const [recordingId, setRecordingId] = useState('')
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [question, setQuestion] = useState('')
  const [error, setError] = useState('')
  const [asking, setAsking] = useState(false)

  useEffect(() => {
    fetchRecordings({ page: 1, pageSize: 50 })
      .then((page) => {
        const ready = page.items.filter((item) => item.status === 'ready')
        setRecordings(ready)
        if (ready[0]) setRecordingId(ready[0].id)
      })
      .catch((err: unknown) => setError(getErrorMessage(err, 'Could not load recordings.')))
  }, [])

  useEffect(() => {
    if (!recordingId) return
    fetchMessages(recordingId)
      .then(setMessages)
      .catch((err: unknown) => setError(getErrorMessage(err, 'Could not load the conversation.')))
  }, [recordingId])

  return (
    <Box>
      <PageHeader
        eyebrow="Assistant"
        title="Ask about a recording"
        subtitle="Answers are sentences from that recording, with timestamps. If the recording does not contain the answer, it says so."
      />
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert> : null}
      {recordings.length === 0 ? (
        <Alert severity="info">Process a recording before asking a question.</Alert>
      ) : (
        <Stack spacing={2}>
          <TextField select label="Recording" value={recordingId} onChange={(event) => setRecordingId(event.target.value)}>
            {recordings.map((item) => (
              <MenuItem key={item.id} value={item.id}>
                {item.title}
              </MenuItem>
            ))}
          </TextField>
          <Paper sx={{ p: 2, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            {messages.length === 0 ? (
              <Typography color="text.secondary">Ask something that was discussed in the recording.</Typography>
            ) : (
              messages.map((message) => (
                <Box key={message.id} sx={{ mb: 1.5 }}>
                  <Typography variant="overline">{message.role === 'user' ? 'You' : 'Answer'}</Typography>
                  <Typography sx={{ whiteSpace: 'pre-wrap' }}>{message.content}</Typography>
                  {message.citations.map((citation) => (
                    <Button
                      key={`${message.id}-${citation.start_seconds}`}
                      component={RouterLink}
                      to={`/app/recordings/${citation.recording_id}?t=${citation.start_seconds}`}
                      size="small"
                    >
                      {formatClock(citation.start_seconds)}
                    </Button>
                  ))}
                </Box>
              ))
            )}
          </Paper>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}>
            <TextField fullWidth label="Question" value={question} onChange={(event) => setQuestion(event.target.value)} />
            <Button
              variant="contained"
              disabled={asking || !recordingId || question.trim().length < 2}
              onClick={() => {
                setAsking(true)
                void askRecording({ recordingId, question: question.trim() })
                  .then(async () => {
                    setQuestion('')
                    setMessages(await fetchMessages(recordingId))
                  })
                  .catch((err: unknown) => setError(getErrorMessage(err, 'Could not answer that.')))
                  .finally(() => setAsking(false))
              }}
            >
              Ask
            </Button>
          </Stack>
        </Stack>
      )}
    </Box>
  )
}
