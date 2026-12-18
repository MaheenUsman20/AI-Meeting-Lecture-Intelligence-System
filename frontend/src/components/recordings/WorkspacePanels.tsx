import ContentCopyOutlinedIcon from '@mui/icons-material/ContentCopyOutlined'
import {
  Alert,
  Box,
  Button,
  Chip,
  MenuItem,
  Paper,
  Skeleton,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import { useEffect, useState } from 'react'
import { EmptyState } from '../feedback/PageHeader.tsx'
import { useSnackbar } from '../feedback/useSnackbar.ts'
import {
  askRecording,
  downloadExport,
  fetchActions,
  fetchChapters,
  fetchFlashcards,
  fetchMessages,
  fetchNotes,
  fetchQuestions,
  fetchSpeakers,
  fetchSummaries,
  fetchTranscript,
  regenerateSummaries,
  renameSpeaker,
  saveAction,
  saveSummary,
  type ActionItem,
  type Chapter,
  type ChatMessage,
  type Flashcard,
  type Speaker,
  type StudyNote,
  type StudyQuestion,
  type Summary,
  type TranscriptSegment,
} from '../../services/intelligenceApi.ts'
import { getErrorMessage } from '../../utils/errors.ts'
import { formatClock } from '../../utils/format.ts'

function Timestamp({ seconds, onSeek }: { seconds: number; onSeek: (seconds: number) => void }) {
  return (
    <Button size="small" onClick={() => onSeek(seconds)} sx={{ minWidth: 64, px: 1 }}>
      {formatClock(seconds)}
    </Button>
  )
}

export function WorkspacePanels({
  recordingId,
  tab,
  ready,
  onSeek,
}: {
  recordingId: string
  tab: number
  ready: boolean
  onSeek: (seconds: number) => void
}) {
  const notify = useSnackbar()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [segments, setSegments] = useState<TranscriptSegment[]>([])
  const [chapters, setChapters] = useState<Chapter[]>([])
  const [summaries, setSummaries] = useState<Summary[]>([])
  const [notes, setNotes] = useState<StudyNote[]>([])
  const [questions, setQuestions] = useState<StudyQuestion[]>([])
  const [cards, setCards] = useState<Flashcard[]>([])
  const [actions, setActions] = useState<ActionItem[]>([])
  const [speakers, setSpeakers] = useState<Speaker[]>([])
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [drafts, setDrafts] = useState<Record<string, string>>({})
  const [question, setQuestion] = useState('')
  const [asking, setAsking] = useState(false)
  const [revealed, setRevealed] = useState<Record<string, boolean>>({})
  const requestKey = `${recordingId}:${tab}:${ready}`
  const [seenKey, setSeenKey] = useState('')
  if (ready && tab !== 0 && requestKey !== seenKey) {
    setSeenKey(requestKey)
    setLoading(true)
    setError('')
  }

  useEffect(() => {
    if (!ready || tab === 0) return
    let active = true
    const loaders = [
      fetchTranscript(recordingId).then((rows) => active && setSegments(rows)),
      fetchChapters(recordingId).then((rows) => active && setChapters(rows)),
      fetchSummaries(recordingId).then((rows) => {
        if (!active) return
        setSummaries(rows)
        setDrafts(Object.fromEntries(rows.map((row) => [row.id, row.content])))
      }),
      fetchNotes(recordingId).then((rows) => active && setNotes(rows)),
      fetchQuestions(recordingId).then((rows) => active && setQuestions(rows)),
      fetchFlashcards(recordingId).then((rows) => active && setCards(rows)),
      fetchActions(recordingId).then((rows) => active && setActions(rows)),
      fetchSpeakers(recordingId).then((rows) => active && setSpeakers(rows)),
      fetchMessages(recordingId).then((rows) => active && setMessages(rows)),
    ]
    Promise.all(loaders)
      .catch((err: unknown) => {
        if (active) setError(getErrorMessage(err, 'Could not load this section.'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [recordingId, ready, tab])

  if (!ready) {
    return (
      <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
        <EmptyState
          icon={<ContentCopyOutlinedIcon />}
          title="Process the recording first"
          body="This section is filled from the transcript. Start processing on the Overview tab, then come back."
        />
      </Paper>
    )
  }
  if (loading) return <Skeleton variant="rounded" height={220} />
  if (error) return <Alert severity="error">{error}</Alert>

  if (tab === 1) {
    return (
      <Stack spacing={1.25}>
        <Stack direction="row" spacing={1} sx={{ justifyContent: 'flex-end' }}>
          <Button
            startIcon={<ContentCopyOutlinedIcon />}
            onClick={() => {
              void navigator.clipboard.writeText(segments.map((row) => row.text).join('\n'))
              notify('Transcript copied.')
            }}
          >
            Copy
          </Button>
          <Button onClick={() => void downloadExport(recordingId, 'txt').catch((err: unknown) => notify(getErrorMessage(err, 'Export failed.'), 'error'))}>
            TXT
          </Button>
          <Button onClick={() => void downloadExport(recordingId, 'pdf').catch((err: unknown) => notify(getErrorMessage(err, 'Export failed.'), 'error'))}>
            PDF
          </Button>
        </Stack>
        {segments.map((row) => (
          <Paper key={row.id} sx={{ p: 1.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center', mb: 0.5 }}>
              <Timestamp seconds={row.start_seconds} onSeek={onSeek} />
              <Typography variant="body2" color="text.secondary">
                {row.speaker_name || 'Speaker'}
              </Typography>
              {row.topic_label ? <Chip size="small" label={row.topic_label.replaceAll('_', ' ')} /> : null}
            </Stack>
            <Typography>{row.text}</Typography>
          </Paper>
        ))}
        {speakers.length > 0 ? (
          <Paper sx={{ p: 2, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Typography variant="h6">Speaker names</Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
              These are labels, not identified people. Rename them for your own notes.
            </Typography>
            <Stack spacing={1}>
              {speakers.map((speaker) => (
                <TextField
                  key={speaker.id}
                  label={speaker.label}
                  defaultValue={speaker.display_name}
                  onBlur={(event) => {
                    const value = event.target.value.trim()
                    if (!value || value === speaker.display_name) return
                    void renameSpeaker(speaker.id, value)
                      .then(() => notify('Speaker name saved.'))
                      .catch((err: unknown) => notify(getErrorMessage(err, 'Could not rename the speaker.'), 'error'))
                  }}
                />
              ))}
            </Stack>
          </Paper>
        ) : null}
      </Stack>
    )
  }

  if (tab === 2) {
    return (
      <Stack spacing={1.25}>
        {chapters.length === 0 ? <Alert severity="info">No topic changes were found.</Alert> : null}
        {chapters.map((chapter) => (
          <Paper key={chapter.id} sx={{ p: 2, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
              <Timestamp seconds={chapter.start_seconds} onSeek={onSeek} />
              <Typography variant="h6">{chapter.title}</Typography>
            </Stack>
            <Typography sx={{ mt: 1 }}>{chapter.summary_text}</Typography>
          </Paper>
        ))}
      </Stack>
    )
  }

  if (tab === 3) {
    return (
      <Stack spacing={1.5}>
        <Button
          sx={{ alignSelf: 'flex-start' }}
          onClick={() => {
            void regenerateSummaries(recordingId)
              .then((rows) => {
                setSummaries(rows)
                setDrafts(Object.fromEntries(rows.map((row) => [row.id, row.content])))
                notify('Summary rebuilt from the transcript.')
              })
              .catch((err: unknown) => notify(getErrorMessage(err, 'Could not regenerate the summary.'), 'error'))
          }}
        >
          Regenerate from transcript
        </Button>
        {summaries.map((summary) => (
          <Paper key={summary.id} sx={{ p: 2, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Typography variant="h6">
              {summary.kind === 'executive' ? 'Meeting notes' : summary.kind === 'detailed' ? 'By chapter' : 'Short'}
              {summary.edited ? ' · edited' : ''}
            </Typography>
            <TextField
              fullWidth
              multiline
              minRows={summary.kind === 'executive' ? 8 : 3}
              sx={{ mt: 1.5, '& textarea': { lineHeight: 1.6 } }}
              value={drafts[summary.id] ?? summary.content}
              onChange={(event) => setDrafts((current) => ({ ...current, [summary.id]: event.target.value }))}
            />
            <Button
              sx={{ mt: 1 }}
              variant="outlined"
              onClick={() => {
                void saveSummary(summary.id, drafts[summary.id] ?? summary.content)
                  .then((saved) => {
                    setSummaries((current) => current.map((item) => (item.id === saved.id ? saved : item)))
                    notify('Summary saved.')
                  })
                  .catch((err: unknown) => notify(getErrorMessage(err, 'Could not save the summary.'), 'error'))
              }}
            >
              Save
            </Button>
          </Paper>
        ))}
      </Stack>
    )
  }

  if (tab === 4) {
    return (
      <Stack spacing={1.25}>
        {notes.length === 0 ? <Alert severity="info">No study notes were found in this recording.</Alert> : null}
        {notes.map((note) => (
          <Paper key={note.id} sx={{ p: 2, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
              {note.start_seconds != null ? <Timestamp seconds={note.start_seconds} onSeek={onSeek} /> : null}
              <Typography variant="h6">{note.heading}</Typography>
              <Chip size="small" label={note.kind} />
            </Stack>
            <Typography sx={{ mt: 1 }}>{note.content}</Typography>
          </Paper>
        ))}
        {cards.map((card) => (
          <Paper key={card.id} sx={{ p: 2, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Typography variant="overline">Flashcard</Typography>
            <Typography sx={{ fontWeight: 650 }}>{card.front}</Typography>
            {revealed[card.id] ? <Typography sx={{ mt: 1 }}>{card.back}</Typography> : null}
            <Button sx={{ mt: 1 }} onClick={() => setRevealed((current) => ({ ...current, [card.id]: !current[card.id] }))}>
              {revealed[card.id] ? 'Hide answer' : 'Show answer'}
            </Button>
          </Paper>
        ))}
        {cards.length > 0 ? (
          <Button sx={{ alignSelf: 'flex-start' }} onClick={() => void downloadExport(recordingId, 'csv', 'flashcards')}>
            Download flashcards CSV
          </Button>
        ) : null}
      </Stack>
    )
  }

  if (tab === 5) {
    return (
      <Stack spacing={1.25}>
        {questions.length === 0 ? <Alert severity="info">No questions were found in this recording.</Alert> : null}
        {questions.map((item) => (
          <Paper key={item.id} sx={{ p: 2, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
              {item.start_seconds != null ? <Timestamp seconds={item.start_seconds} onSeek={onSeek} /> : null}
              <Chip size="small" label={item.kind === 'mcq' ? 'From the transcript' : 'Spoken question'} />
            </Stack>
            <Typography sx={{ mt: 1, fontWeight: 650 }}>{item.prompt}</Typography>
            {item.choices ? (
              <Stack spacing={0.5} sx={{ mt: 1 }}>
                {item.choices.map((choice) => (
                  <Typography key={choice} color={revealed[item.id] && choice === item.answer ? 'primary' : 'text.primary'}>
                    {choice}
                  </Typography>
                ))}
              </Stack>
            ) : null}
            <Button sx={{ mt: 1 }} onClick={() => setRevealed((current) => ({ ...current, [item.id]: !current[item.id] }))}>
              {revealed[item.id] ? 'Hide source' : 'Show source'}
            </Button>
            {revealed[item.id] ? (
              <Typography sx={{ mt: 1 }} color="text.secondary">
                {item.source_text}
              </Typography>
            ) : null}
          </Paper>
        ))}
      </Stack>
    )
  }

  if (tab === 6) {
    return (
      <Stack spacing={1.25}>
        {actions.length === 0 ? <Alert severity="info">No action items were stated in this recording.</Alert> : null}
        {actions.map((item) => (
          <Paper key={item.id} sx={{ p: 2, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Typography>{item.task}</Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
              Source: {item.source_text}
            </Typography>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ mt: 1.5 }}>
              <TextField
                label="Assignee"
                defaultValue={item.assignee ?? ''}
                onBlur={(event) => {
                  void saveAction(item.id, { assignee: event.target.value }).catch((err: unknown) =>
                    notify(getErrorMessage(err, 'Could not update the action.'), 'error'),
                  )
                }}
              />
              <TextField
                label="Deadline as spoken"
                defaultValue={item.deadline_text ?? ''}
                onBlur={(event) => {
                  void saveAction(item.id, { deadline_text: event.target.value }).catch((err: unknown) =>
                    notify(getErrorMessage(err, 'Could not update the action.'), 'error'),
                  )
                }}
              />
              <TextField
                select
                label="Status"
                defaultValue={item.status}
                onChange={(event) => {
                  void saveAction(item.id, { status: event.target.value })
                    .then((saved) => setActions((current) => current.map((row) => (row.id === saved.id ? saved : row))))
                    .catch((err: unknown) => notify(getErrorMessage(err, 'Could not update the action.'), 'error'))
                }}
              >
                <MenuItem value="open">Open</MenuItem>
                <MenuItem value="done">Done</MenuItem>
              </TextField>
            </Stack>
          </Paper>
        ))}
        {actions.length > 0 ? (
          <Button sx={{ alignSelf: 'flex-start' }} onClick={() => void downloadExport(recordingId, 'csv', 'actions')}>
            Download CSV
          </Button>
        ) : null}
      </Stack>
    )
  }

  return (
    <Stack spacing={1.5}>
      <Box>
        {messages.map((message) => (
          <Paper key={message.id} sx={{ p: 1.75, mb: 1, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Typography variant="overline">{message.role === 'user' ? 'You' : 'Answer'}</Typography>
            <Typography sx={{ whiteSpace: 'pre-wrap' }}>{message.content}</Typography>
            {message.citations.map((citation) => (
              <Button key={`${message.id}-${citation.start_seconds}`} size="small" onClick={() => onSeek(citation.start_seconds)}>
                {formatClock(citation.start_seconds)} · {citation.text.slice(0, 80)}
              </Button>
            ))}
          </Paper>
        ))}
      </Box>
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}>
        <TextField
          fullWidth
          label="Ask about this recording"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
        />
        <Button
          variant="contained"
          disabled={asking || question.trim().length < 2}
          onClick={() => {
            setAsking(true)
            void askRecording({ recordingId, question: question.trim() })
              .then(async (result) => {
                setQuestion('')
                setMessages(await fetchMessages(recordingId))
                if (result.citations.length === 0) notify('The recording did not contain an answer.')
              })
              .catch((err: unknown) => notify(getErrorMessage(err, 'Could not ask that question.'), 'error'))
              .finally(() => setAsking(false))
          }}
        >
          Ask
        </Button>
      </Stack>
    </Stack>
  )
}
