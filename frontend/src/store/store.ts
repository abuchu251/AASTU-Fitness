import { configureStore } from '@reduxjs/toolkit'
import workoutsReducer from './slices/workoutsSlice'
import leaderboardReducer from './slices/leaderboardSlice'
import achievementsReducer from './slices/achievementsSlice'
import notificationsReducer from './slices/notificationsSlice'
import websocketReducer from './slices/websocketSlice'
import authReducer from './slices/authSlice'

export const store = configureStore({
  reducer: {
    workouts: workoutsReducer,
    leaderboard: leaderboardReducer,
    achievements: achievementsReducer,
    notifications: notificationsReducer,
    websocket: websocketReducer,
    auth: authReducer,
  },
})

export type RootState = ReturnType<typeof store.getState>
export type AppDispatch = typeof store.dispatch

