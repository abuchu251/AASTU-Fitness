import { store } from '@/store/store'
import { addAchievement } from '@/store/slices/achievementsSlice'
import { updateLeaderboard } from '@/store/slices/leaderboardSlice'
import { addNotification } from '@/store/slices/notificationsSlice'
import { setConnected, setConnecting, setError, setLastMessage } from '@/store/slices/websocketSlice'
import type { Achievement } from '@/types/achievement'
import type { LeaderboardEntry } from '@/types/leaderboard'
import type { Notification } from '@/types/notification'

interface WebSocketMessage {
  eventId: string
  eventType: string
  timestamp: string
  data: any
}

class WebSocketManager {
  private ws: WebSocket | null = null
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 3000 // 3 seconds
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  private heartbeatInterval: ReturnType<typeof setInterval> | null = null
  private url: string

  constructor(url?: string) {
    this.url = url || import.meta.env.VITE_WS_URL || 'ws://localhost/ws'
  }

  connect(): void {
    // Don't connect if no URL is provided
    if (!this.url) {
      console.log('[WebSocket] No WebSocket URL configured, skipping connection')
      return
    }
    if (this.ws?.readyState === WebSocket.OPEN) {
      console.log('[WebSocket] Already connected')
      return
    }

    if (this.ws?.readyState === WebSocket.CONNECTING) {
      console.log('[WebSocket] Connection already in progress')
      return
    }

    try {
      store.dispatch(setConnecting(true))
      console.log(`[WebSocket] Connecting to ${this.url}`)

      this.ws = new WebSocket(this.url)

      this.ws.onopen = () => {
        console.log('[WebSocket] Connected - setting state to connected')
        // Dispatch state updates
        store.dispatch(setConnected(true))
        store.dispatch(setConnecting(false))
        store.dispatch(setError(null))
        this.reconnectAttempts = 0
        this.startHeartbeat()
        // Verify state was updated
        const state = store.getState().websocket
        console.log('[WebSocket] State after connection:', {
          connected: state.connected,
          connecting: state.connecting,
          error: state.error
        })
        // Force a small delay to ensure state propagates
        setTimeout(() => {
          const updatedState = store.getState().websocket
          console.log('[WebSocket] State after delay:', {
            connected: updatedState.connected,
            connecting: updatedState.connecting
          })
        }, 100)
      }

      this.ws.onmessage = (event) => {
        try {
          const message: WebSocketMessage = JSON.parse(event.data)
          console.log('[WebSocket] Message received:', message)
          store.dispatch(setLastMessage(message))
          this.handleMessage(message)
        } catch (error) {
          console.error('[WebSocket] Error parsing message:', error)
        }
      }

      this.ws.onerror = (error) => {
        console.error('[WebSocket] Error:', error)
        store.dispatch(setError('WebSocket connection error'))
        store.dispatch(setConnecting(false))
      }

      this.ws.onclose = (event) => {
        console.log('[WebSocket] Connection closed', event.code, event.reason)
        store.dispatch(setConnected(false))
        store.dispatch(setConnecting(false))
        this.stopHeartbeat()

        // Attempt to reconnect if not a normal closure
        if (event.code !== 1000 && this.reconnectAttempts < this.maxReconnectAttempts) {
          this.scheduleReconnect()
        } else if (this.reconnectAttempts >= this.maxReconnectAttempts) {
          store.dispatch(setError('Failed to reconnect after multiple attempts'))
        }
      }
    } catch (error) {
      console.error('[WebSocket] Connection error:', error)
      store.dispatch(setError('Failed to establish WebSocket connection'))
      store.dispatch(setConnecting(false))
    }
  }

  private scheduleReconnect(): void {
    this.reconnectAttempts++
    const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1) // Exponential backoff

    console.log(`[WebSocket] Scheduling reconnect attempt ${this.reconnectAttempts} in ${delay}ms`)

    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer)
    }

    this.reconnectTimer = setTimeout(() => {
      console.log(`[WebSocket] Reconnecting (attempt ${this.reconnectAttempts})...`)
      this.connect()
    }, delay)
  }

  private startHeartbeat(): void {
    // Send ping every 30 seconds to keep connection alive
    this.heartbeatInterval = setInterval(() => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        this.ws.send(JSON.stringify({ type: 'ping' }))
      }
    }, 30000)
  }

  private stopHeartbeat(): void {
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval)
      this.heartbeatInterval = null
    }
  }

  private handleMessage(message: any): void {
    // Handle connection message (uses 'type' instead of 'eventType')
    if (message.type === 'connection' || message.type === 'pong') {
      console.log('[WebSocket] Connection message:', message.message || message.type)
      return
    }

    // Handle event messages (use eventType or type)
    const eventType = message.eventType || message.type
    
    switch (eventType) {
      case 'achievement.unlocked':
        this.handleAchievementUnlocked(message.data)
        break
      case 'leaderboard.updated':
        this.handleLeaderboardUpdated(message.data)
        break
      case 'notification.created':
      case 'workout.created':
      case 'workout.finished':
      case 'user.registered':
      case 'event.joined':
      case 'challenge.created':
      case 'challenge.approved':
      case 'challenge.rejected':
        this.handleNotificationCreated(message.data)
        break
      case 'workout.recorded':
        // Workout recorded events are handled by notifications
        // Just log it, notifications will come separately
        console.log('[WebSocket] Workout recorded:', message.data)
        break
      default:
        console.log('[WebSocket] Unhandled event type:', eventType, message)
    }
  }

  private handleAchievementUnlocked(data: any): void {
    const achievement: Achievement = {
      achievement_id: data.achievementId || data.achievement_id,
      user_id: data.userId || data.user_id,
      type: data.type,
      level: data.level,
      points: data.points,
      reason: data.reason || null,
      created_at: new Date().toISOString(),
    }
    store.dispatch(addAchievement(achievement))
    console.log('[WebSocket] Achievement added to store:', achievement)
  }

  private handleLeaderboardUpdated(data: any): void {
    // If the data contains leaderboard entries, update them
    if (Array.isArray(data.entries)) {
      const entries: LeaderboardEntry[] = data.entries.map((entry: any) => ({
        user_id: entry.user_id || entry.userId,
        total_points: entry.total_points || entry.totalPoints,
        rank: entry.rank,
      }))
      store.dispatch(updateLeaderboard(entries))
      console.log('[WebSocket] Leaderboard updated:', entries)
    } else if (data.user_id || data.userId) {
      // Single entry update - fetch full leaderboard instead
      // This is a simplified approach; in production, you might want to update just the single entry
      console.log('[WebSocket] Single leaderboard entry updated, consider fetching full leaderboard')
    }
  }

  private handleNotificationCreated(data: any): void {
    const notification: Notification = {
      id: data.id || 0,
      notification_id: data.notification_id || data.notificationId,
      event_type: data.event_type || data.eventType,
      channel: data.channel,
      status: data.status || 'sent',
      created_at: data.created_at || data.createdAt || new Date().toISOString(),
      payload: data.payload || data,
    }
    store.dispatch(addNotification(notification))
    console.log('[WebSocket] Notification added to store:', notification)
  }

  disconnect(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }

    this.stopHeartbeat()

    if (this.ws) {
      this.ws.close(1000, 'Client disconnect')
      this.ws = null
    }

    store.dispatch(setConnected(false))
    store.dispatch(setConnecting(false))
    console.log('[WebSocket] Disconnected')
  }

  send(message: any): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message))
    } else {
      console.warn('[WebSocket] Cannot send message, connection not open')
    }
  }

  isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN
  }
}

// Create singleton instance
export const wsManager = new WebSocketManager()

// Export for use in components
export default wsManager

