import MenuBookOutlinedIcon from '@mui/icons-material/MenuBookOutlined'
import GroupsOutlinedIcon from '@mui/icons-material/GroupsOutlined'
import UploadFileOutlinedIcon from '@mui/icons-material/UploadFileOutlined'
import { Box, Button, Container, Stack, Typography } from '@mui/material'
import type { ReactNode } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { useAppSelector } from '../app/hooks.ts'
import { Logo } from '../components/brand/Logo.tsx'

const steps = [
  { title: 'Bring the recording in', body: 'Drop in an audio or video file, or paste a direct file link. Hosted players such as YouTube are declined.' },
  { title: 'Keep it in your library', body: 'Each recording stays on your account, with its length, type, and consent recorded.' },
  { title: 'Turn it into notes', body: 'Process the recording into a transcript, chapters, a summary, study notes, and action items.' },
]

export function LandingPage() {
  const user = useAppSelector((state) => state.auth.user)
  return (
    <Box>
      <Box component="header" sx={{ position: 'sticky', top: 0, zIndex: 2, backdropFilter: 'blur(12px)', bgcolor: 'background.default', borderBottom: 1, borderColor: 'divider' }}>
        <Container sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', py: 1.5 }}>
          <Logo />
          <Stack direction="row" spacing={1}>
            {user ? (
              <Button component={RouterLink} to="/app" variant="contained">
                Open workspace
              </Button>
            ) : (
              <>
                <Button component={RouterLink} to="/login" color="inherit">
                  Sign in
                </Button>
                <Button component={RouterLink} to="/register" variant="contained">
                  Get started
                </Button>
              </>
            )}
          </Stack>
        </Container>
      </Box>

      <Container sx={{ py: { xs: 6, md: 10 } }}>
        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1.15fr 0.85fr' }, gap: { xs: 4, md: 8 }, alignItems: 'center' }}>
          <Box>
            <Typography variant="overline" color="text.secondary" sx={{ letterSpacing: '0.16em' }}>
              Lectures and meetings
            </Typography>
            <Typography variant="h2" component="h1" sx={{ mt: 1, fontSize: { xs: 40, md: 58 }, lineHeight: 1.05 }}>
              A private desk for recordings you still need to understand.
            </Typography>
            <Typography color="text.secondary" sx={{ mt: 2.5, fontSize: 18, maxWidth: 540 }}>
              MindScribe keeps lectures, meetings, interviews, and seminars in one library. Upload a file, name it, and return when you are ready to work through it.
            </Typography>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mt: 4 }}>
              <Button component={RouterLink} to={user ? '/app/upload' : '/register'} variant="contained" size="large">
                {user ? 'Upload a recording' : 'Create a free account'}
              </Button>
              <Button component={RouterLink} to={user ? '/app' : '/login'} size="large" variant="outlined">
                {user ? 'Go to dashboard' : 'Sign in'}
              </Button>
            </Stack>
          </Box>
          <Box
            sx={{
              borderRadius: 4,
              p: 2.5,
              border: 1,
              borderColor: 'divider',
              bgcolor: 'background.paper',
              boxShadow: '0 24px 60px rgba(21, 37, 54, 0.08)',
            }}
          >
            <Typography variant="overline" color="text.secondary">
              Workspace
            </Typography>
            <Typography variant="h5" sx={{ mt: 0.5 }}>
              Your recordings, in one place
            </Typography>
            <Stack spacing={1.25} sx={{ mt: 2.5 }}>
              {['Overview', 'Transcript', 'Chapters', 'Summary', 'Action items'].map((label, index) => (
                <Box key={label} sx={{ display: 'flex', justifyContent: 'space-between', gap: 2, py: 1.1, borderTop: index === 0 ? 0 : 1, borderColor: 'divider' }}>
                  <Typography sx={{ fontWeight: 600 }}>{label}</Typography>
                  <Typography variant="body2" color="text.secondary">
                    {index === 0 ? 'In your library' : 'After processing'}
                  </Typography>
                </Box>
              ))}
            </Stack>
          </Box>
        </Box>

        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr 1fr' }, gap: 2, mt: { xs: 6, md: 10 } }}>
          {steps.map((step, index) => (
            <Box key={step.title} sx={{ p: 2.5, borderRadius: 3, bgcolor: 'background.paper', border: 1, borderColor: 'divider' }}>
              <Typography variant="overline" color="secondary">
                0{index + 1}
              </Typography>
              <Typography variant="h6" sx={{ mt: 1 }}>
                {step.title}
              </Typography>
              <Typography color="text.secondary" sx={{ mt: 1 }}>
                {step.body}
              </Typography>
            </Box>
          ))}
        </Box>

        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 2, mt: 2 }}>
          <AudienceCard icon={<MenuBookOutlinedIcon />} title="For study" body="Lectures and seminars are tagged so notes, questions, and flashcards have a home once processing begins." />
          <AudienceCard icon={<GroupsOutlinedIcon />} title="For meetings" body="Meetings and interviews stay separate from coursework, ready for decisions and action items later." />
        </Box>
      </Container>

      <Box component="footer" sx={{ borderTop: 1, borderColor: 'divider', py: 3 }}>
        <Container sx={{ display: 'flex', justifyContent: 'space-between', gap: 2, flexWrap: 'wrap' }}>
          <Stack direction="row" spacing={1} sx={{ alignItems: 'center', color: 'text.secondary' }}>
            <UploadFileOutlinedIcon fontSize="small" />
            <Typography variant="body2">Files are stored for your account only.</Typography>
          </Stack>
          <Typography variant="body2" color="text.secondary">
            MindScribe
          </Typography>
        </Container>
      </Box>
    </Box>
  )
}

function AudienceCard({ icon, title, body }: { icon: ReactNode; title: string; body: string }) {
  return (
    <Box sx={{ p: 2.5, borderRadius: 3, bgcolor: 'background.paper', border: 1, borderColor: 'divider' }}>
      <Box sx={{ color: 'primary.main' }}>{icon}</Box>
      <Typography variant="h6" sx={{ mt: 1 }}>
        {title}
      </Typography>
      <Typography color="text.secondary" sx={{ mt: 1 }}>
        {body}
      </Typography>
    </Box>
  )
}
