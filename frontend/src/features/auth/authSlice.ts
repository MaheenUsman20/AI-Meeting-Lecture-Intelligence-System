import { createAsyncThunk, createSlice, type PayloadAction } from '@reduxjs/toolkit'
import {
  loginAccount,
  logoutAccount,
  registerAccount,
} from '../../services/authApi.ts'
import { api } from '../../services/api.ts'
import { tokenStorage } from '../../services/tokenStorage.ts'
import type { TokenPair, User } from '../../types/models.ts'
import { getErrorMessage } from '../../utils/errors.ts'

interface AuthState {
  user: User | null
  accessToken: string | null
  refreshToken: string | null
  initialized: boolean
}

const initialState: AuthState = {
  user: null,
  accessToken: tokenStorage.getAccess(),
  refreshToken: tokenStorage.getRefresh(),
  initialized: false,
}

export const bootstrap = createAsyncThunk('auth/bootstrap', async () => {
  if (!tokenStorage.getAccess()) return null
  try {
    const { data } = await api.get<User>('/api/v1/auth/me')
    return data
  } catch {
    tokenStorage.clear()
    return null
  }
})

export const login = createAsyncThunk(
  'auth/login',
  async (body: { email: string; password: string }, { rejectWithValue }) => {
    try {
      const data = await loginAccount(body)
      tokenStorage.set(data.access_token, data.refresh_token)
      return data
    } catch (error) {
      return rejectWithValue(getErrorMessage(error, 'Could not sign in.'))
    }
  },
)

export const register = createAsyncThunk(
  'auth/register',
  async (body: { email: string; full_name: string; password: string }, { rejectWithValue }) => {
    try {
      const data = await registerAccount(body)
      tokenStorage.set(data.access_token, data.refresh_token)
      return data
    } catch (error) {
      return rejectWithValue(getErrorMessage(error, 'Could not create the account.'))
    }
  },
)

export const logout = createAsyncThunk('auth/logout', async () => {
  const refresh = tokenStorage.getRefresh()
  try {
    await logoutAccount(refresh)
  } catch {
    // The local session still ends if the network call fails.
  }
  tokenStorage.clear()
})

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    tokensUpdated(state, action: PayloadAction<{ accessToken: string; refreshToken: string }>) {
      state.accessToken = action.payload.accessToken
      state.refreshToken = action.payload.refreshToken
    },
    sessionCleared(state) {
      state.user = null
      state.accessToken = null
      state.refreshToken = null
      state.initialized = true
    },
    userUpdated(state, action: PayloadAction<User>) {
      state.user = action.payload
    },
    sessionReplaced(state, action: PayloadAction<TokenPair>) {
      state.user = action.payload.user
      state.accessToken = action.payload.access_token
      state.refreshToken = action.payload.refresh_token
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(bootstrap.fulfilled, (state, action) => {
        state.initialized = true
        state.user = action.payload
        state.accessToken = tokenStorage.getAccess()
        state.refreshToken = tokenStorage.getRefresh()
      })
      .addCase(bootstrap.rejected, (state) => {
        state.initialized = true
        state.user = null
        state.accessToken = null
        state.refreshToken = null
      })
      .addCase(login.fulfilled, (state, action) => {
        state.user = action.payload.user
        state.accessToken = action.payload.access_token
        state.refreshToken = action.payload.refresh_token
        state.initialized = true
      })
      .addCase(register.fulfilled, (state, action) => {
        state.user = action.payload.user
        state.accessToken = action.payload.access_token
        state.refreshToken = action.payload.refresh_token
        state.initialized = true
      })
      .addCase(logout.fulfilled, (state) => {
        state.user = null
        state.accessToken = null
        state.refreshToken = null
        state.initialized = true
      })
  },
})

export const { tokensUpdated, sessionCleared, userUpdated, sessionReplaced } = authSlice.actions
export default authSlice.reducer
