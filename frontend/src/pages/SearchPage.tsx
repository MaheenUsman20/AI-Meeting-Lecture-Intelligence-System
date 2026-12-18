import { Alert, Box, Button, MenuItem, Paper, Stack, TextField, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material'
import { useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { PageHeader } from '../components/feedback/PageHeader.tsx'
import { searchKnowledge, type SearchHit } from '../services/intelligenceApi.ts'
import type { RecordingType } from '../types/models.ts'
import { getErrorMessage } from '../utils/errors.ts'
import { formatClock, TYPE_LABELS } from '../utils/format.ts'

export function SearchPage() {
  const [query, setQuery] = useState('')
  const [mode, setMode] = useState<'keyword' | 'semantic'>('keyword')
  const [recordingType, setRecordingType] = useState<RecordingType | ''>('')
  const [hits, setHits] = useState<SearchHit[]>([])
  const [error, setError] = useState('')
  const [searched, setSearched] = useState(false)
  const [busy, setBusy] = useState(false)

  async function runSearch() {
    setBusy(true)
    setError('')
    try {
      setHits(await searchKnowledge({ q: query.trim(), mode, recordingType }))
      setSearched(true)
    } catch (err) {
      setError(getErrorMessage(err, 'Search failed.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Box>
      <PageHeader
        eyebrow="Search"
        title="Search knowledge"
        subtitle="Keyword search matches the words. Semantic search matches the meaning of a processed transcript."
      />
      <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
        <Stack spacing={1.5}>
          <TextField
            label="Search your recordings"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && query.trim().length >= 2) void runSearch()
            }}
          />
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}>
            <ToggleButtonGroup
              exclusive
              value={mode}
              onChange={(_event, value: 'keyword' | 'semantic' | null) => {
                if (value) setMode(value)
              }}
            >
              <ToggleButton value="keyword">Keyword</ToggleButton>
              <ToggleButton value="semantic">Semantic</ToggleButton>
            </ToggleButtonGroup>
            <TextField select label="Type" value={recordingType} onChange={(event) => setRecordingType(event.target.value as RecordingType | '')} sx={{ minWidth: 160 }}>
              <MenuItem value="">All types</MenuItem>
              {Object.entries(TYPE_LABELS).map(([value, label]) => (
                <MenuItem key={value} value={value}>
                  {label}
                </MenuItem>
              ))}
            </TextField>
            <Button variant="contained" disabled={busy || query.trim().length < 2} onClick={() => void runSearch()}>
              Search
            </Button>
          </Stack>
        </Stack>
      </Paper>
      {error ? <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert> : null}
      <Stack spacing={1.25} sx={{ mt: 2 }}>
        {searched && hits.length === 0 ? <Alert severity="info">No transcript lines matched.</Alert> : null}
        {hits.map((hit) => (
          <Paper key={`${hit.segment_id}-${hit.start_seconds}`} sx={{ p: 2, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Typography variant="body2" color="text.secondary">
              {hit.recording_title} · {TYPE_LABELS[hit.recording_type as RecordingType] ?? hit.recording_type}
              {hit.speaker ? ` · ${hit.speaker}` : ''}
              {hit.score != null ? ` · ${Math.round(hit.score * 100)}% match` : ''}
            </Typography>
            <Typography sx={{ mt: 0.75 }}>{hit.text}</Typography>
            <Button component={RouterLink} to={`/app/recordings/${hit.recording_id}?t=${hit.start_seconds}`} sx={{ mt: 1, px: 0 }}>
              Play at {formatClock(hit.start_seconds)}
            </Button>
          </Paper>
        ))}
      </Stack>
    </Box>
  )
}
