import { Box, Button, Paper, Stack, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material'
import { useEffect, useState } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { useAppDispatch, useAppSelector } from '../app/hooks.ts'
import { PageHeader } from '../components/feedback/PageHeader.tsx'
import { themeModeSet, type ThemeMode } from '../features/ui/uiSlice.ts'
import { fetchModels, type TrainedModel } from '../services/intelligenceApi.ts'

export function SettingsPage() {
  const dispatch = useAppDispatch()
  const mode = useAppSelector((state) => state.ui.mode)
  const user = useAppSelector((state) => state.auth.user)
  const [models, setModels] = useState<TrainedModel[]>([])

  useEffect(() => {
    fetchModels().then(setModels).catch(() => setModels([]))
  }, [])

  return (
    <Box>
      <PageHeader eyebrow="Settings" title="Preferences" subtitle="Appearance and account controls for this browser." />
      <Stack spacing={2}>
        <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
          <Typography variant="h6">Appearance</Typography>
          <Typography color="text.secondary" sx={{ mt: 0.5, mb: 2 }}>
            The choice is saved on this device.
          </Typography>
          <ToggleButtonGroup
            exclusive
            value={mode}
            onChange={(_event, value: ThemeMode | null) => {
              if (value) dispatch(themeModeSet(value))
            }}
            aria-label="Theme"
          >
            <ToggleButton value="light">Light</ToggleButton>
            <ToggleButton value="dark">Dark</ToggleButton>
          </ToggleButtonGroup>
        </Paper>
        <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
          <Typography variant="h6">Account</Typography>
          <Typography sx={{ mt: 1 }}>{user?.full_name}</Typography>
          <Typography color="text.secondary">{user?.email}</Typography>
          <Button component={RouterLink} to="/app/profile" sx={{ mt: 2 }} variant="outlined">
            Edit profile
          </Button>
        </Paper>
        <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
          <Typography variant="h6">Trained text models</Typography>
          <Typography color="text.secondary" sx={{ mt: 0.5, mb: 1.5 }}>
            Scores are from hand-written sentences that were not used for training. Speech transcription uses the published Whisper base model and is not trained here.
          </Typography>
          {models.length === 0 ? (
            <Typography color="text.secondary">Model scores are not available yet.</Typography>
          ) : (
            <Stack spacing={1}>
              {models.map((model) => (
                <Box key={model.name}>
                  <Typography sx={{ fontWeight: 700 }}>{model.name.replaceAll('_', ' ')}</Typography>
                  <Typography variant="body2" color="text.secondary">
                    Accuracy {pct(model.accuracy)} · precision {pct(model.precision)} · recall {pct(model.recall)} · F1 {pct(model.f1)}
                  </Typography>
                </Box>
              ))}
            </Stack>
          )}
        </Paper>
        <Paper sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
          <Typography variant="h6">Recordings</Typography>
          <Typography color="text.secondary" sx={{ mt: 1 }}>
            Files are available only to the account that uploaded them. Upload asks for consent because a recording may contain other people’s voices.
          </Typography>
        </Paper>
      </Stack>
    </Box>
  )
}

function pct(value: number | null): string {
  if (value == null) return '—'
  return `${Math.round(value * 100)}%`
}
