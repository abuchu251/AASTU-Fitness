import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit'
import { achievementApi } from '@/services/api/achievements'
import type { Achievement } from '@/types/achievement'

interface AchievementsState {
  achievements: Achievement[]
  loading: boolean
  error: string | null
  currentUserId: string | null
}

const initialState: AchievementsState = {
  achievements: [],
  loading: false,
  error: null,
  currentUserId: null,
}

// Async thunk for fetching user achievements
export const fetchAchievements = createAsyncThunk(
  'achievements/fetch',
  async (userId: string, { rejectWithValue }) => {
    try {
      const response = await achievementApi.getUserAchievements(userId)
      return { userId, achievements: response }
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch achievements')
    }
  }
)

const achievementsSlice = createSlice({
  name: 'achievements',
  initialState,
  reducers: {
    addAchievement: (state, action: PayloadAction<Achievement>) => {
      // Check if achievement already exists
      const exists = state.achievements.some(
        (ach) => ach.achievement_id === action.payload.achievement_id
      )
      if (!exists) {
        state.achievements.push(action.payload)
        // Sort by created_at descending
        state.achievements.sort((a, b) => 
          new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
        )
      }
    },
    setCurrentUser: (state, action: PayloadAction<string>) => {
      state.currentUserId = action.payload
    },
    clearError: (state) => {
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchAchievements.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchAchievements.fulfilled, (state, action: PayloadAction<{ userId: string; achievements: Achievement[] }>) => {
        state.loading = false
        state.achievements = action.payload.achievements
        state.currentUserId = action.payload.userId
        state.error = null
      })
      .addCase(fetchAchievements.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string || 'Failed to fetch achievements'
      })
  },
})

export const { addAchievement, setCurrentUser, clearError } = achievementsSlice.actions
export default achievementsSlice.reducer

