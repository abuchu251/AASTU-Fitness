import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit'
import { workoutApi } from '@/services/api/workouts'
import type { WorkoutSubmission, WorkoutSubmissionResponse, WorkoutRecord } from '@/types/workout'

interface WorkoutsState {
  submissionStatus: 'idle' | 'loading' | 'success' | 'error'
  lastSubmittedWorkout: WorkoutSubmissionResponse | null
  workouts: WorkoutRecord[]
  loading: boolean
  error: string | null
}

const initialState: WorkoutsState = {
  submissionStatus: 'idle',
  lastSubmittedWorkout: null,
  workouts: [],
  loading: false,
  error: null,
}

// Async thunk for submitting workout
export const submitWorkout = createAsyncThunk(
  'workouts/submit',
  async (workoutData: WorkoutSubmission, { rejectWithValue }) => {
    try {
      const response = await workoutApi.submitWorkout(workoutData)
      return response
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to submit workout')
    }
  }
)

// Async thunk for fetching workouts
export const fetchWorkouts = createAsyncThunk(
  'workouts/fetch',
  async (params: { userId?: string; status?: string; limit?: number } = {}, { rejectWithValue }) => {
    try {
      const workouts = await workoutApi.getWorkouts(params.userId, params.status, params.limit || 50)
      return workouts
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch workouts')
    }
  }
)

const workoutsSlice = createSlice({
  name: 'workouts',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null
    },
    clearLastSubmission: (state) => {
      state.lastSubmittedWorkout = null
    },
    addWorkout: (state, action: PayloadAction<WorkoutRecord>) => {
      state.workouts.unshift(action.payload)
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(submitWorkout.pending, (state) => {
        state.submissionStatus = 'loading'
        state.error = null
      })
      .addCase(submitWorkout.fulfilled, (state, action: PayloadAction<WorkoutSubmissionResponse>) => {
        state.submissionStatus = 'success'
        state.lastSubmittedWorkout = action.payload
        state.error = null
        // If status is pending, show info message instead of success
      })
      .addCase(submitWorkout.rejected, (state, action) => {
        state.submissionStatus = 'error'
        state.error = action.payload as string || 'Failed to submit workout'
      })
      .addCase(fetchWorkouts.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchWorkouts.fulfilled, (state, action: PayloadAction<WorkoutRecord[]>) => {
        state.loading = false
        state.workouts = action.payload
        state.error = null
      })
      .addCase(fetchWorkouts.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string || 'Failed to fetch workouts'
      })
  },
})

export const { clearError, clearLastSubmission, addWorkout } = workoutsSlice.actions
export default workoutsSlice.reducer

