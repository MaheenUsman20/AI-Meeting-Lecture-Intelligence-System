import UploadFileOutlinedIcon from '@mui/icons-material/UploadFileOutlined'
import { Alert, Box, Button, Paper, Skeleton, Stack, Typography } from '@mui/material'
import { useEffect, useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { useAppSelector } from '../app/hooks.ts'
import { chartColors } from '../app/theme.ts'
import { EmptyState, PageHeader } from '../components/feedback/PageHeader.tsx'
import { RecordingRow } from '../components/recordings/RecordingRow.tsx'
import { fetchDashboard } from '../services/analyticsApi.ts'
import type { DashboardStats } from '../types/models.ts'
import { firstName, formatAudioLength, formatDay, formatWhen, TYPE_LABELS } from '../utils/format.ts'
import { getErrorMessage } from '../utils/errors.ts'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { RecordingType } from '../types/models.ts'

export function DashboardPage() {
  const user = useAppSelector((state) => state.auth.user)
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    fetchDashboard()
      .then((data) => {
        if (active) setStats(data)
      })
      .catch((err: unknown) => {
        if (active) setError(getErrorMessage(err, 'Could not load the dashboard.'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  return (
    <Box>
      <PageHeader
        eyebrow="Dashboard"
        title={user ? `Hello, ${firstName(user.full_name)}` : 'Dashboard'}
        subtitle="A private view of the recordings in your library."
        action={
          <Button component={RouterLink} to="/app/upload" variant="contained" startIcon={<UploadFileOutlinedIcon />}>
            Upload
          </Button>
        }
      />
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert> : null}
      {loading || !stats ? (
        <Stack spacing={2}>
          <Skeleton variant="rounded" height={96} />
          <Skeleton variant="rounded" height={220} />
        </Stack>
      ) : (
        <Stack spacing={2.5}>
          <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', lg: 'repeat(4, 1fr)' }, gap: 2 }}>
            <Stat label="Recordings" value={String(stats.total_recordings)} hint="In your library" />
            <Stat label="Audio collected" value={formatAudioLength(stats.total_audio_seconds)} hint="From files with a readable length" />
            <Stat label="Summaries" value={String(stats.total_summaries)} hint="Created after processing" />
            <Stat
              label="Time saved"
              value={stats.estimated_time_saved_seconds > 0 ? formatAudioLength(stats.estimated_time_saved_seconds) : '—'}
              hint="Estimate: half the length of processed recordings"
            />
          </Box>

          <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', lg: '1.4fr 0.8fr' }, gap: 2 }}>
            <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
              <Typography variant="h6">Recent recordings</Typography>
              {stats.recent_recordings.length === 0 ? (
                <Box sx={{ mt: 2 }}>
                  <EmptyState
                    icon={<UploadFileOutlinedIcon />}
                    title="No recordings yet"
                    body="Upload a lecture, meeting, interview, or seminar. It will show up here with its length and type."
                    action={
                      <Button component={RouterLink} to="/app/upload" variant="contained">
                        Upload a recording
                      </Button>
                    }
                  />
                </Box>
              ) : (
                <Stack spacing={1.25} sx={{ mt: 2 }}>
                  {stats.recent_recordings.map((recording) => (
                    <RecordingRow key={recording.id} recording={recording} />
                  ))}
                </Stack>
              )}
            </Paper>
            <Stack spacing={2}>
              <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
                <Typography variant="h6">By category</Typography>
                {stats.recordings_by_type.length === 0 ? (
                  <Typography color="text.secondary" sx={{ mt: 1.5 }}>
                    Categories appear after the first upload.
                  </Typography>
                ) : (
                  <Stack spacing={1} sx={{ mt: 2 }}>
                    {stats.recordings_by_type.map((item, index) => (
                      <Stack key={item.recording_type} direction="row" sx={{ justifyContent: 'space-between' }}>
                        <Typography>{TYPE_LABELS[item.recording_type as RecordingType] ?? item.recording_type}</Typography>
                        <Typography sx={{ color: chartColors[index % chartColors.length], fontWeight: 700 }}>{item.count}</Typography>
                      </Stack>
                    ))}
                  </Stack>
                )}
              </Paper>
              <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
                <Typography variant="h6">Processing queue</Typography>
                <Typography color="text.secondary" sx={{ mt: 1 }}>
                  {stats.processing_count === 0
                    ? 'Nothing is processing right now.'
                    : `${stats.processing_count} recording${stats.processing_count === 1 ? '' : 's'} in progress.`}
                </Typography>
              </Paper>
            </Stack>
          </Box>

          <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', lg: '1.1fr 0.9fr' }, gap: 2 }}>
            <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none', height: 320 }}>
              <Typography variant="h6">Uploads, last 14 days</Typography>
              <Box sx={{ height: 240, mt: 1 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={stats.uploads_by_day.map((day) => ({ ...day, label: formatDay(day.date) }))}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="label" tick={{ fontSize: 12 }} interval={1} />
                    <YAxis allowDecimals={false} width={28} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#3E5CDB" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </Box>
            </Paper>
            <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
              <Typography variant="h6">Recent activity</Typography>
              {stats.recent_activity.length === 0 ? (
                <Typography color="text.secondary" sx={{ mt: 1.5 }}>
                  Uploads will be listed here.
                </Typography>
              ) : (
                <Stack spacing={1.5} sx={{ mt: 2 }}>
                  {stats.recent_activity.map((item) => (
                    <Box key={`${item.message}-${item.created_at}`}>
                      <Typography sx={{ fontWeight: 600 }}>{item.message}</Typography>
                      <Typography variant="body2" color="text.secondary">
                        {formatWhen(item.created_at)}
                      </Typography>
                    </Box>
                  ))}
                </Stack>
              )}
            </Paper>
          </Box>
        </Stack>
      )}
    </Box>
  )
}

function Stat({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <Paper sx={{ p: 2.25, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
      <Typography variant="body2" color="text.secondary">
        {label}
      </Typography>
      <Typography variant="h4" sx={{ mt: 0.75 }}>
        {value}
      </Typography>
      <Typography variant="caption" color="text.secondary">
        {hint}
      </Typography>
    </Paper>
  )
}
