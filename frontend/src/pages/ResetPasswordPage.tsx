import { Alert, Button, Stack, TextField } from '@mui/material'
import { useState, type FormEvent } from 'react'
import { Link as RouterLink, useSearchParams } from 'react-router-dom'
import { AuthLayout } from '../components/layout/AuthLayout.tsx'
import { resetPassword } from '../services/authApi.ts'
import { getErrorMessage } from '../utils/errors.ts'

export function ResetPasswordPage() {
  const [params] = useSearchParams()
  const token = params.get('token') ?? ''
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      const result = await resetPassword(token, password)
      setMessage(result.detail)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not reset the password.'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthLayout title="Choose a new password" subtitle="Use at least 8 characters, including a letter and a number.">
      <Stack component="form" spacing={2} onSubmit={onSubmit}>
        {!token ? <Alert severity="warning">This reset link is missing a token.</Alert> : null}
        {error ? <Alert severity="error">{error}</Alert> : null}
        {message ? <Alert severity="success">{message}</Alert> : null}
        <TextField label="New password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} required disabled={!token || Boolean(message)} autoComplete="new-password" />
        <Button type="submit" variant="contained" size="large" disabled={loading || !token || Boolean(message)}>
          {loading ? 'Updating…' : 'Update password'}
        </Button>
        <Button component={RouterLink} to="/login" color="inherit">
          Sign in
        </Button>
      </Stack>
    </AuthLayout>
  )
}
