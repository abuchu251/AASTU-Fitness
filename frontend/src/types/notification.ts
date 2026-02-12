/**
 * Notification record from backend API
 */
export interface Notification {
  id: number
  notification_id: string
  event_type: string
  channel: string
  status: string
  created_at: string
  payload: Record<string, any>
}

/**
 * Notification status values
 */
export type NotificationStatus = 'pending' | 'sent' | 'failed'

/**
 * Notification channels
 */
export type NotificationChannel = 'console' | 'email' | 'sms' | 'push' | 'in_app'

/**
 * Notification event types
 */
export type NotificationEventType = 'workout.recorded' | 'achievement.unlocked' | 'test.event' | string

/**
 * Notification with computed display properties
 */
export interface NotificationDisplay extends Notification {
  title?: string
  message?: string
  isRead?: boolean
  timestamp?: Date
}

/**
 * Test notification request payload
 */
export interface TestNotificationRequest {
  event_type: string
  payload: Record<string, any>
  channel?: NotificationChannel
}

