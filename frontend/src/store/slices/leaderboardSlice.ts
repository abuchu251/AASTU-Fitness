import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit'
import { leaderboardApi } from '@/services/api/leaderboard'
import type { LeaderboardEntry } from '@/types/leaderboard'

interface LeaderboardState {
  entries: LeaderboardEntry[]
  loading: boolean
  error: string | null
  lastUpdated: number | null
}

const initialState: LeaderboardState = {
  entries: [],
  loading: false,
  error: null,
  lastUpdated: null,
}

// Async thunk for fetching leaderboard
export const fetchLeaderboard = createAsyncThunk(
  'leaderboard/fetch',
  async (limit: number = 10, { rejectWithValue }) => {
    try {
      const response = await leaderboardApi.getTopUsers(limit)
      return response
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch leaderboard')
    }
  }
)

const leaderboardSlice = createSlice({
  name: 'leaderboard',
  initialState,
  reducers: {
    updateLeaderboard: (state, action: PayloadAction<LeaderboardEntry[]>) => {
      state.entries = action.payload
      state.lastUpdated = Date.now()
    },
    clearError: (state) => {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchLeaderboard.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchLeaderboard.fulfilled, (state, action: PayloadAction<LeaderboardEntry[]>) => {
        state.loading = false
        state.entries = action.payload
        state.lastUpdated = Date.now()
        state.error = null
      })
      .addCase(fetchLeaderboard.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string || 'Failed to fetch leaderboard'
      })
  },
})

export const { updateLeaderboard, clearError } = leaderboardSlice.actions
export default leaderboardSlice.reducer

