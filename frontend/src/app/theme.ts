import { createTheme } from '@mui/material/styles'
import type { ThemeMode } from '../features/ui/uiSlice.ts'

export const chartColors = ['#1E3A5F', '#3E5CDB', '#C4A46B', '#6E8B74', '#8C5E58']

export function createAppTheme(mode: ThemeMode) {
  const light = mode === 'light'
  return createTheme({
    palette: {
      mode,
      primary: { main: light ? '#1E3A5F' : '#B7C7DE' },
      secondary: { main: light ? '#3E5CDB' : '#9AABFF' },
      background: {
        default: light ? '#F3F0E8' : '#0E141C',
        paper: light ? '#FFFCF7' : '#17202B',
      },
      text: {
        primary: light ? '#1A2330' : '#E7EEF6',
        secondary: light ? '#5C6B7A' : '#A9B6C4',
      },
      divider: light ? 'rgba(30, 58, 95, 0.10)' : 'rgba(231, 238, 246, 0.10)',
      success: { main: light ? '#2F6B4F' : '#8FCBAB' },
      warning: { main: light ? '#9A6B2F' : '#E2C08A' },
      error: { main: light ? '#8C3A3A' : '#F0A8A8' },
    },
    shape: { borderRadius: 12 },
    typography: {
      fontFamily: '"Source Sans 3", "Segoe UI", sans-serif',
      h1: { fontFamily: '"Fraunces", Georgia, serif', fontWeight: 560, letterSpacing: '-0.03em' },
      h2: { fontFamily: '"Fraunces", Georgia, serif', fontWeight: 560, letterSpacing: '-0.03em' },
      h3: { fontFamily: '"Fraunces", Georgia, serif', fontWeight: 560, letterSpacing: '-0.02em' },
      h4: { fontFamily: '"Fraunces", Georgia, serif', fontWeight: 560 },
      h5: { fontFamily: '"Fraunces", Georgia, serif', fontWeight: 560 },
      h6: { fontFamily: '"Fraunces", Georgia, serif', fontWeight: 560 },
      button: { fontWeight: 600 },
    },
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          body: { minHeight: '100vh' },
        },
      },
      MuiButton: {
        styleOverrides: {
          root: { textTransform: 'none', borderRadius: 10, paddingInline: 16 },
        },
      },
      MuiPaper: {
        styleOverrides: { root: { backgroundImage: 'none' } },
      },
      MuiOutlinedInput: {
        styleOverrides: { root: { borderRadius: 10 } },
      },
      MuiCard: {
        styleOverrides: { root: { borderRadius: 16, backgroundImage: 'none' } },
      },
    },
  })
}
