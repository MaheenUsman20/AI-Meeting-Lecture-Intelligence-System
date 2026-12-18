import { Alert, Button, Stack, TextField } from '@mui/material'
import { useState, type FormEvent } from 'react'
import { Link as RouterLink, Navigate, useNavigate } from 'react-router-dom'
import { useAppDispatch, useAppSelector } from '../app/hooks.ts'
import { AuthLayout } from '../components/layout/AuthLayout.tsx'
import { register } from '../features/auth/authSlice.ts'
import { readError } from '../utils/errors.ts'

export function RegisterPage() {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const user = useAppSelector((state) => state.auth.user)
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  if (user) return <Navigate to="/app" replace />

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      await dispatch(register({ email, full_name: fullName, password })).unwrap()
      navigate('/app')
    } catch (err) {
      setError(readError(err, 'Could not create the account.'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthLayout title="Create your library" subtitle="A password needs at least 8 characters, with a letter and a number.">
      <Stack component="form" spacing={2} onSubmit={onSubmit}>
        {error ? <Alert severity="error">{error}</Alert> : null}
        <TextField label="Full name" value={fullName} onChange={(event) => setFullName(event.target.value)} required autoComplete="name" />
        <TextField label="Email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
        <TextField label="Password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} required autoComplete="new-password" />
        <Button type="submit" variant="contained" size="large" disabled={loading}>
          {loading ? 'Creating account…' : 'Create account'}
        </Button>
        <Button component={RouterLink} to="/login" color="inherit">
          I already have an account
        </Button>
      </Stack>
    </AuthLayout>
  )
}
