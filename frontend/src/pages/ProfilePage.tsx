import { Alert, Box, Button, Paper, Stack, TextField, Typography } from '@mui/material'
import { useState, type FormEvent } from 'react'
import { useAppDispatch, useAppSelector } from '../app/hooks.ts'
import { PageHeader } from '../components/feedback/PageHeader.tsx'
import { useSnackbar } from '../components/feedback/useSnackbar.ts'
import { sessionReplaced, userUpdated } from '../features/auth/authSlice.ts'
import { changePassword, loginAccount, updateProfile } from '../services/authApi.ts'
import { tokenStorage } from '../services/tokenStorage.ts'
import { getErrorMessage } from '../utils/errors.ts'
import { formatWhen } from '../utils/format.ts'

export function ProfilePage() {
  const dispatch = useAppDispatch()
  const notify = useSnackbar()
  const user = useAppSelector((state) => state.auth.user)
  const [fullName, setFullName] = useState(user?.full_name ?? '')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [error, setError] = useState('')
  const [savingName, setSavingName] = useState(false)
  const [savingPassword, setSavingPassword] = useState(false)

  async function saveName(event: FormEvent) {
    event.preventDefault()
    setSavingName(true)
    setError('')
    try {
      const updated = await updateProfile(fullName)
      dispatch(userUpdated(updated))
      notify('Name updated.')
    } catch (err) {
      setError(getErrorMessage(err, 'Could not update your name.'))
    } finally {
      setSavingName(false)
    }
  }

  async function savePassword(event: FormEvent) {
    event.preventDefault()
    if (!user) return
    setSavingPassword(true)
    setError('')
    try {
      await changePassword(currentPassword, newPassword)
      const session = await loginAccount({ email: user.email, password: newPassword })
      tokenStorage.set(session.access_token, session.refresh_token)
      dispatch(sessionReplaced(session))
      setCurrentPassword('')
      setNewPassword('')
      notify('Password changed. Other sessions need to sign in again.')
    } catch (err) {
      setError(getErrorMessage(err, 'Could not change the password.'))
    } finally {
      setSavingPassword(false)
    }
  }

  return (
    <Box>
      <PageHeader eyebrow="Account" title="Profile" subtitle={user ? `Member since ${formatWhen(user.created_at)}` : ''} />
      {error ? <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert> : null}
      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 2 }}>
        <Paper component="form" onSubmit={saveName} sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
          <Typography variant="h6">Name</Typography>
          <Stack spacing={2} sx={{ mt: 2 }}>
            <TextField label="Email" value={user?.email ?? ''} disabled />
            <TextField label="Full name" value={fullName} onChange={(event) => setFullName(event.target.value)} required />
            <Button type="submit" variant="contained" disabled={savingName || !fullName.trim()}>
              {savingName ? 'Saving…' : 'Save name'}
            </Button>
          </Stack>
        </Paper>
        <Paper component="form" onSubmit={savePassword} sx={{ p: 2.5, border: 1, borderColor: 'divider', boxShadow: 'none' }}>
          <Typography variant="h6">Password</Typography>
          <Stack spacing={2} sx={{ mt: 2 }}>
            <TextField label="Current password" type="password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} required autoComplete="current-password" />
            <TextField label="New password" type="password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} required autoComplete="new-password" />
            <Button type="submit" variant="contained" disabled={savingPassword}>
              {savingPassword ? 'Updating…' : 'Change password'}
            </Button>
          </Stack>
        </Paper>
      </Box>
    </Box>
  )
}
