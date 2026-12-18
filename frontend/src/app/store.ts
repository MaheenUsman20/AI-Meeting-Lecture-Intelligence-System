import { configureStore } from '@reduxjs/toolkit'
import authReducer, { sessionCleared, tokensUpdated } from '../features/auth/authSlice.ts'
import uiReducer from '../features/ui/uiSlice.ts'
import { onSessionExpired, onTokensRefreshed } from '../services/tokenStorage.ts'

export const store = configureStore({
  reducer: {
    auth: authReducer,
    ui: uiReducer,
  },
})

onTokensRefreshed((accessToken, refreshToken) => {
  store.dispatch(tokensUpdated({ accessToken, refreshToken }))
})

onSessionExpired(() => {
  store.dispatch(sessionCleared())
})

export type RootState = ReturnType<typeof store.getState>
export type AppDispatch = typeof store.dispatch
