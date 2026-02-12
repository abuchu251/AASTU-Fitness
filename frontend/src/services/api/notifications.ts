import { notificationClient } from './client'
import { Notification } from '@/types/notification'

export interface GetNotificationsParams {
  userId: string
  status?: 'pending' | 'sent' | 'failed'
  limit?: number
}

export const notificationApi = {
  /**
   * Get notifications for a user
   * @param params Query parameters (userId, optional status filter, limit)
   * @returns List of notifications for the user
   */
  getUserNotifications: async (params: GetNotificationsParams): Promise<Notification[]> => {
    const { userId, status, limit = 50 } = params
    const response = await notificationClient.get<Notification[]>(
      `/api/v1/notifications/${userId}`,
      {
        params: {
          ...(status && { status }),
          limit,
        },
      }
    )
    return response.data
  },

  /**
   * Send a test notification (for demos/testing)
   * @param userId User ID to send notification to
   * @param eventType Event type
   * @param payload Notification payload
   * @param channel Notification channel (default: 'console')
   * @returns Notification response
   */
  sendTestNotification: async (
    userId: string,
    eventType: string,
    payload: Record<string, any>,
    channel: string = 'console'
  ): Promise<{
    message: string
    notification_id: string
    status: string
    channel: string
  }> => {
    const response = await notificationClient.post(
      `/api/v1/notifications/send-test/${userId}`,
      {
        event_type: eventType,
        payload,
        channel,
      }
    )
    return response.data
  },

  /**
   * Health check endpoint
   * @returns Service health status
   */
  healthCheck: async (): Promise<{ status: string; service: string }> => {
    const response = await notificationClient.get<{ status: string; service: string }>('/health')
    return response.data
  },
}
