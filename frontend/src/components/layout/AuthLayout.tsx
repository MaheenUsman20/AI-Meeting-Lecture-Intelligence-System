import { Box, Paper, Stack, Typography } from '@mui/material'
import type { ReactNode } from 'react'
import { Logo } from '../brand/Logo.tsx'

export function AuthLayout({ children, title, subtitle }: { children: ReactNode; title: string; subtitle: string }) {
  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'grid',
        gridTemplateColumns: { xs: '1fr', md: '1.05fr 0.95fr' },
      }}
    >
      <Box
        sx={{
          display: { xs: 'none', md: 'flex' },
          flexDirection: 'column',
          justifyContent: 'space-between',
          p: 6,
          color: '#F4F0E6',
          background: 'radial-gradient(1200px 500px at -10% -20%, rgba(228,201,138,0.18), transparent 50%), #152536',
        }}
      >
        <Logo tone="inverse" />
        <Box>
          <Typography variant="h3" sx={{ color: '#F4F0E6', maxWidth: 460 }}>
            Long recordings, kept as something you can return to.
          </Typography>
          <Typography sx={{ mt: 2, maxWidth: 420, color: 'rgba(244,240,230,0.78)' }}>
            Upload a lecture or a meeting. Your library stays private until transcripts, chapters, and notes are ready.
          </Typography>
        </Box>
        <Typography variant="body2" sx={{ color: 'rgba(244,240,230,0.6)' }}>
          MP3, WAV, M4A, MP4, MOV, WEBM
        </Typography>
      </Box>
      <Box sx={{ display: 'grid', placeItems: 'center', px: 2, py: 6 }}>
        <Paper elevation={0} sx={{ width: '100%', maxWidth: 440, p: { xs: 2.5, sm: 4 }, border: 1, borderColor: 'divider' }}>
          <Stack spacing={1} sx={{ mb: 3, display: { md: 'none' } }}>
            <Logo />
          </Stack>
          <Typography variant="h4" component="h1">
            {title}
          </Typography>
          <Typography color="text.secondary" sx={{ mt: 1, mb: 3 }}>
            {subtitle}
          </Typography>
          {children}
        </Paper>
      </Box>
    </Box>
  )
}
