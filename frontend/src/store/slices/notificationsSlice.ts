import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit'
import { notificationApi } from '@/services/api/notifications'
import type { Notification, NotificationStatus } from '@/types/notification'

interface NotificationsState {
  notifications: Notification[]
  loading: boolean
  error: string | null
  unreadCount: number
  currentUserId: string | null
}

const initialState: NotificationsState = {
  notifications: [],
  loading: false,
  error: null,
  unreadCount: 0,
  currentUserId: null,
}

// Async thunk for fetching user notifications
export const fetchNotifications = createAsyncThunk(
  'notifications/fetch',
  async (params: { userId: string; status?: NotificationStatus; limit?: number }, { rejectWithValue }) => {
    try {
      const response = await notificationApi.getUserNotifications(params)
      return { userId: params.userId, notifications: response }
    } catch (error: any) {
      return rejectWithValue(error.response?.data?.detail || 'Failed to fetch notifications')
    }
  }
)

const notificationsSlice = createSlice({
  name: 'notifications',
  initialState,
  reducers: {
    addNotification: (state, action: PayloadAction<Notification>) => {
      // Check if notification already exists
      const exists = state.notifications.some(
        (notif) => notif.notification_id === action.payload.notification_id
      )
      if (!exists) {
        state.notifications.unshift(action.payload) // Add to beginning
        if (action.payload.status === 'sent') {
          state.unreadCount += 1
        }
      }
    },
    markAsRead: (state, action: PayloadAction<string>) => {
      const notification = state.notifications.find(
        (notif) => notif.notification_id === action.payload
      )
      if (notification && state.unreadCount > 0) {
        state.unreadCount -= 1
      }
    },
    setCurrentUser: (state, action: PayloadAction<string>) => {
      state.currentUserId = action.payload
    },
    clearError: (state) => {
      state.error = null
    },
    clearNotifications: (state) => {
      state.notifications = []
      state.unreadCount = 0
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchNotifications.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(fetchNotifications.fulfilled, (state, action: PayloadAction<{ userId: string; notifications: Notification[] }>) => {
        state.loading = false
        state.notifications = action.payload.notifications
        state.currentUserId = action.payload.userId
        // Count unread notifications (assuming 'sent' status means unread for demo)
        state.unreadCount = action.payload.notifications.filter(
          (notif) => notif.status === 'sent'
        ).length
        state.error = null
      })
      .addCase(fetchNotifications.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string || 'Failed to fetch notifications'
      })
  },
})

export const { addNotification, markAsRead, setCurrentUser, clearError, clearNotifications } = notificationsSlice.actions
export default notificationsSlice.reducer

