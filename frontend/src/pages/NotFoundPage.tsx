import { Button, Stack, Typography } from '@mui/material'
import { Link as RouterLink } from 'react-router-dom'

export function NotFoundPage() {
  return (
    <Stack spacing={2} sx={{ py: 8, alignItems: 'flex-start' }}>
      <Typography variant="h3">This page is not in the library.</Typography>
      <Typography color="text.secondary">The address does not match a MindScribe page.</Typography>
      <Button component={RouterLink} to="/" variant="contained">
        Go home
      </Button>
    </Stack>
  )
}
