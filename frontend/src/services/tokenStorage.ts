const ACCESS = 'mindscribe.access'
const REFRESH = 'mindscribe.refresh'

type TokenListener = (access: string, refresh: string) => void
type SessionListener = () => void

let tokenListener: TokenListener | null = null
let sessionListener: SessionListener | null = null

export const tokenStorage = {
  getAccess(): string | null {
    return localStorage.getItem(ACCESS)
  },
  getRefresh(): string | null {
    return localStorage.getItem(REFRESH)
  },
  set(access: string, refresh: string) {
    localStorage.setItem(ACCESS, access)
    localStorage.setItem(REFRESH, refresh)
  },
  clear() {
    localStorage.removeItem(ACCESS)
    localStorage.removeItem(REFRESH)
  },
}

export function onTokensRefreshed(listener: TokenListener) {
  tokenListener = listener
}

export function onSessionExpired(listener: SessionListener) {
  sessionListener = listener
}

export function notifyTokens(access: string, refresh: string) {
  tokenStorage.set(access, refresh)
  tokenListener?.(access, refresh)
}

export function notifySessionExpired() {
  tokenStorage.clear()
  sessionListener?.()
}
