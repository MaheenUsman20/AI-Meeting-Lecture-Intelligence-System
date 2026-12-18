import { Alert, Box, Paper, Skeleton, Stack, Typography } from '@mui/material'
import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { PageHeader } from '../components/feedback/PageHeader.tsx'
import { fetchDashboard } from '../services/analyticsApi.ts'
import type { DashboardStats } from '../types/models.ts'
import { getErrorMessage } from '../utils/errors.ts'
import { formatAudioLength, formatDay, TYPE_LABELS } from '../utils/format.ts'
import type { RecordingType } from '../types/models.ts'

export function AnalyticsPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    fetchDashboard()
      .then(setStats)
      .catch((err: unknown) => setError(getErrorMessage(err, 'Could not load analytics.')))
  }, [])

  return (
    <Box>
      <PageHeader
        eyebrow="Analytics"
        title="How your library is growing"
        subtitle="Counts come from your library. Time saved is an estimate from processed recordings."
      />
      {error ? <Alert severity="error">{error}</Alert> : null}
      {!stats ? (
        <Skeleton variant="rounded" height={320} />
      ) : (
        <Stack spacing={2}>
          <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr 1fr' }, gap: 2 }}>
            <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
              <Typography color="text.secondary">Recordings</Typography>
              <Typography variant="h3">{stats.total_recordings}</Typography>
            </Paper>
            <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
              <Typography color="text.secondary">Collected audio</Typography>
              <Typography variant="h3">{formatAudioLength(stats.total_audio_seconds)}</Typography>
            </Paper>
            <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
              <Typography color="text.secondary">Notes and summaries</Typography>
              <Typography variant="h3">{stats.total_notes + stats.total_summaries}</Typography>
              <Typography variant="caption" color="text.secondary">
                Study notes plus one short summary per processed recording. Time saved {formatAudioLength(stats.estimated_time_saved_seconds)}.
              </Typography>
            </Paper>
          </Box>
          <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none', height: 360 }}>
            <Typography variant="h6">Uploads by day</Typography>
            <Box sx={{ height: 280 }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.uploads_by_day.map((day) => ({ ...day, label: formatDay(day.date) }))}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="label" interval={1} tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} width={28} />
                  <Tooltip />
                  <Bar dataKey="count" name="Uploads" fill="#1E3A5F" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </Box>
          </Paper>
          <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
            <Typography variant="h6">Categories</Typography>
            {stats.recordings_by_type.length === 0 ? (
              <Typography color="text.secondary" sx={{ mt: 1 }}>
                Upload a recording to see the mix of lectures, meetings, and other types.
              </Typography>
            ) : (
              <Stack spacing={1} sx={{ mt: 1.5 }}>
                {stats.recordings_by_type.map((item) => (
                  <Stack key={item.recording_type} direction="row" sx={{ justifyContent: 'space-between' }}>
                    <Typography>{TYPE_LABELS[item.recording_type as RecordingType] ?? item.recording_type}</Typography>
                    <Typography sx={{ fontWeight: 700 }}>{item.count}</Typography>
                  </Stack>
                ))}
              </Stack>
            )}
          </Paper>
        </Stack>
      )}
    </Box>
  )
}
