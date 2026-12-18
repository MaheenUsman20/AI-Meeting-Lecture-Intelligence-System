import { Alert, Button, Stack, TextField } from '@mui/material'
import { useState, type FormEvent } from 'react'
import { Link as RouterLink } from 'react-router-dom'
import { AuthLayout } from '../components/layout/AuthLayout.tsx'
import { requestPasswordReset } from '../services/authApi.ts'
import { getErrorMessage } from '../utils/errors.ts'

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setMessage('')
    try {
      const result = await requestPasswordReset(email)
      setMessage(`${result.detail} In local development the reset link is written to the API log.`)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not start a password reset.'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthLayout title="Reset your password" subtitle="We will prepare a reset link for this email if an account exists.">
      <Stack component="form" spacing={2} onSubmit={onSubmit}>
        {error ? <Alert severity="error">{error}</Alert> : null}
        {message ? <Alert severity="success">{message}</Alert> : null}
        <TextField label="Email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
        <Button type="submit" variant="contained" size="large" disabled={loading}>
          {loading ? 'Sending…' : 'Send reset link'}
        </Button>
        <Button component={RouterLink} to="/login" color="inherit">
          Back to sign in
        </Button>
      </Stack>
    </AuthLayout>
  )
}
