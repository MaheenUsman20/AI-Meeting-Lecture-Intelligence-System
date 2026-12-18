import { Alert, Snackbar } from '@mui/material'
import { useCallback, useMemo, useState, type ReactNode } from 'react'
import { SnackbarContext } from './useSnackbar.ts'

type Severity = 'success' | 'error' | 'info' | 'warning'

interface Notice {
  message: string
  severity: Severity
}

export function SnackbarProvider({ children }: { children: ReactNode }) {
  const [notice, setNotice] = useState<Notice & { open: boolean }>({
    open: false,
    message: '',
    severity: 'success',
  })

  const notify = useCallback((message: string, severity: Severity = 'success') => {
    setNotice({ open: true, message, severity })
  }, [])

  const value = useMemo(() => notify, [notify])

  return (
    <SnackbarContext.Provider value={value}>
      {children}
      <Snackbar
        open={notice.open}
        autoHideDuration={4000}
        onClose={() => setNotice((current) => ({ ...current, open: false }))}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert severity={notice.severity} variant="filled" onClose={() => setNotice((current) => ({ ...current, open: false }))} sx={{ width: '100%' }}>
          {notice.message}
        </Alert>
      </Snackbar>
    </SnackbarContext.Provider>
  )
}
