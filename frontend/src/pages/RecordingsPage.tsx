import SearchOutlinedIcon from '@mui/icons-material/SearchOutlined'
import { Alert, Box, MenuItem, Pagination, Skeleton, Stack, TextField } from '@mui/material'
import { useEffect, useState } from 'react'
import { PageHeader } from '../components/feedback/PageHeader.tsx'
import { EmptyState } from '../components/feedback/PageHeader.tsx'
import { RecordingRow } from '../components/recordings/RecordingRow.tsx'
import { fetchRecordings } from '../services/recordingsApi.ts'
import type { Recording, RecordingType } from '../types/models.ts'
import { getErrorMessage } from '../utils/errors.ts'

export function RecordingsPage() {
  const [query, setQuery] = useState('')
  const [debounced, setDebounced] = useState('')
  const [recordingType, setRecordingType] = useState<RecordingType | ''>('')
  const [page, setPage] = useState(1)
  const [items, setItems] = useState<Recording[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const pageSize = 8

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebounced(query)
      setPage(1)
    }, 300)
    return () => window.clearTimeout(timer)
  }, [query])

  useEffect(() => {
    let active = true
    fetchRecordings({ page, q: debounced, recordingType })
      .then((data) => {
        if (!active) return
        setItems(data.items)
        setTotal(data.total)
        setError('')
      })
      .catch((err: unknown) => {
        if (active) setError(getErrorMessage(err, 'Could not load recordings.'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [page, debounced, recordingType])

  const pages = Math.max(1, Math.ceil(total / pageSize))
  const filtered = Boolean(debounced || recordingType)

  return (
    <Box>
      <PageHeader eyebrow="Library" title="My recordings" subtitle="Search by title or narrow the list by the kind of recording." />
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mb: 2.5 }}>
        <TextField label="Search titles" value={query} onChange={(event) => setQuery(event.target.value)} fullWidth />
        <TextField select label="Type" value={recordingType} onChange={(event) => { setRecordingType(event.target.value as RecordingType | ''); setPage(1); setLoading(true) }} sx={{ minWidth: { sm: 180 } }}>
          <MenuItem value="">All types</MenuItem>
          <MenuItem value="lecture">Lecture</MenuItem>
          <MenuItem value="meeting">Meeting</MenuItem>
          <MenuItem value="interview">Interview</MenuItem>
          <MenuItem value="seminar">Seminar</MenuItem>
          <MenuItem value="other">Other</MenuItem>
        </TextField>
      </Stack>
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert> : null}
      {loading ? (
        <Stack spacing={1.25}>
          <Skeleton variant="rounded" height={72} />
          <Skeleton variant="rounded" height={72} />
          <Skeleton variant="rounded" height={72} />
        </Stack>
      ) : items.length === 0 ? (
        <EmptyState
          icon={<SearchOutlinedIcon />}
          title={filtered ? 'Nothing matches' : 'Your library is empty'}
          body={filtered ? 'Try another title or type.' : 'Upload a recording and it will be listed here.'}
        />
      ) : (
        <Stack spacing={1.25}>
          {items.map((recording) => (
            <RecordingRow key={recording.id} recording={recording} />
          ))}
          {pages > 1 ? (
            <Pagination page={page} count={pages} onChange={(_event, value) => { setPage(value); setLoading(true) }} sx={{ alignSelf: 'center', pt: 1 }} />
          ) : null}
        </Stack>
      )}
    </Box>
  )
}
