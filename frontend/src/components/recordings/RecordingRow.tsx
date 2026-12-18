import ChevronRightIcon from '@mui/icons-material/ChevronRight'
import { Box, Paper, Stack, Typography } from '@mui/material'
import { useNavigate } from 'react-router-dom'
import type { Recording } from '../../types/models.ts'
import { formatDuration, formatWhen } from '../../utils/format.ts'
import { StatusChip, TypeChip } from './StatusChip.tsx'

export function RecordingRow({ recording }: { recording: Recording }) {
  const navigate = useNavigate()
  return (
    <Paper
      onClick={() => navigate(`/app/recordings/${recording.id}`)}
      sx={{
        p: 2,
        border: 1,
        borderColor: 'divider',
        cursor: 'pointer',
        boxShadow: 'none',
        transition: 'border-color 160ms ease, transform 160ms ease',
        '&:hover': { borderColor: 'primary.main', transform: 'translateY(-1px)' },
      }}
    >
      <Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}>
        <Box sx={{ flex: 1, minWidth: 0 }}>
          <Typography sx={{ fontWeight: 600 }} noWrap>
            {recording.title}
          </Typography>
          <Typography variant="body2" color="text.secondary" noWrap>
            {formatWhen(recording.created_at)} · {formatDuration(recording.duration_seconds)}
          </Typography>
        </Box>
        <Stack direction="row" spacing={1} sx={{ display: { xs: 'none', sm: 'flex' }, alignItems: 'center' }}>
          <TypeChip type={recording.recording_type} />
          <StatusChip status={recording.status} />
        </Stack>
        <ChevronRightIcon color="action" />
      </Stack>
    </Paper>
  )
}
