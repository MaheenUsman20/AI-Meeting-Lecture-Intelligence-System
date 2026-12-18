import { createSlice, type PayloadAction } from '@reduxjs/toolkit'

export type ThemeMode = 'light' | 'dark'

const stored = localStorage.getItem('mindscribe.theme')
const initialMode: ThemeMode = stored === 'dark' ? 'dark' : 'light'

const uiSlice = createSlice({
  name: 'ui',
  initialState: { mode: initialMode },
  reducers: {
    themeModeSet(state, action: PayloadAction<ThemeMode>) {
      state.mode = action.payload
      localStorage.setItem('mindscribe.theme', action.payload)
    },
  },
})

export const { themeModeSet } = uiSlice.actions
export default uiSlice.reducer
