import { createContext, useContext } from 'react'

type Severity = 'success' | 'error' | 'info' | 'warning'

export const SnackbarContext = createContext<(message: string, severity?: Severity) => void>(() => {})

export function useSnackbar() {
  return useContext(SnackbarContext)
}
