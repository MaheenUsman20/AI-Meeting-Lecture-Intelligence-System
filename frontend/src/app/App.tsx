import { CssBaseline, ThemeProvider } from '@mui/material'
import { useEffect, useMemo, type ReactNode } from 'react'
import { BrowserRouter, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import { useAppDispatch, useAppSelector } from './hooks.ts'
import { createAppTheme } from './theme.ts'
import { FullScreenLoader } from '../components/feedback/FullScreenLoader.tsx'
import { SnackbarProvider } from '../components/feedback/SnackbarProvider.tsx'
import { AppShell } from '../components/layout/AppShell.tsx'
import { bootstrap } from '../features/auth/authSlice.ts'
import { AnalyticsPage } from '../pages/AnalyticsPage.tsx'
import { AssistantPage } from '../pages/AssistantPage.tsx'
import { DashboardPage } from '../pages/DashboardPage.tsx'
import { ForgotPasswordPage } from '../pages/ForgotPasswordPage.tsx'
import { LandingPage } from '../pages/LandingPage.tsx'
import { LoginPage } from '../pages/LoginPage.tsx'
import { NotFoundPage } from '../pages/NotFoundPage.tsx'
import { ProfilePage } from '../pages/ProfilePage.tsx'
import { RecordingDetailPage } from '../pages/RecordingDetailPage.tsx'
import { RecordingsPage } from '../pages/RecordingsPage.tsx'
import { RegisterPage } from '../pages/RegisterPage.tsx'
import { ResetPasswordPage } from '../pages/ResetPasswordPage.tsx'
import { SearchPage } from '../pages/SearchPage.tsx'
import { SettingsPage } from '../pages/SettingsPage.tsx'
import { UploadPage } from '../pages/UploadPage.tsx'

function AuthBootstrap({ children }: { children: ReactNode }) {
  const dispatch = useAppDispatch()
  const initialized = useAppSelector((state) => state.auth.initialized)
  useEffect(() => {
    void dispatch(bootstrap())
  }, [dispatch])
  if (!initialized) return <FullScreenLoader />
  return children
}

function Protected() {
  const user = useAppSelector((state) => state.auth.user)
  const location = useLocation()
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return <Outlet />
}

export function App() {
  const mode = useAppSelector((state) => state.ui.mode)
  const theme = useMemo(() => createAppTheme(mode), [mode])

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <SnackbarProvider>
        <AuthBootstrap>
          <BrowserRouter>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />
              <Route element={<Protected />}>
                <Route element={<AppShell />}>
                  <Route path="/app" element={<DashboardPage />} />
                  <Route path="/app/recordings" element={<RecordingsPage />} />
                  <Route path="/app/recordings/:id" element={<RecordingDetailPage />} />
                  <Route path="/app/upload" element={<UploadPage />} />
                  <Route path="/app/search" element={<SearchPage />} />
                  <Route path="/app/assistant" element={<AssistantPage />} />
                  <Route path="/app/analytics" element={<AnalyticsPage />} />
                  <Route path="/app/settings" element={<SettingsPage />} />
                  <Route path="/app/profile" element={<ProfilePage />} />
                </Route>
              </Route>
              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </BrowserRouter>
        </AuthBootstrap>
      </SnackbarProvider>
    </ThemeProvider>
  )
}
