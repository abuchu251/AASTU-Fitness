import { useEffect, useState } from 'react'
import { useAppDispatch, useAppSelector } from '@/store/hooks'
import { fetchNotifications, markAsRead, setCurrentUser } from '@/store/slices/notificationsSlice'
import { Card, Spinner, Alert, Badge, Input, Button } from '@/components/common'
import type { Notification } from '@/types/notification'

interface NotificationCenterProps {
  userId?: string
  showFilter?: boolean
}

const NotificationCenter = ({ userId = '', showFilter = true }: NotificationCenterProps) => {
  const dispatch = useAppDispatch()
  const { notifications, loading, error, unreadCount, currentUserId } = useAppSelector(
    (state) => state.notifications
  )
  const [inputUserId, setInputUserId] = useState(userId)
  const [filterStatus, setFilterStatus] = useState<string>('all')
  const [filterChannel, setFilterChannel] = useState<string>('all')

  useEffect(() => {
    if (userId) {
      setInputUserId(userId)
      dispatch(setCurrentUser(userId))
      dispatch(fetchNotifications({ userId, limit: 50 }))
    }
  }, [dispatch, userId])

  const handleFetch = () => {
    if (inputUserId.trim()) {
      dispatch(setCurrentUser(inputUserId.trim()))
      dispatch(fetchNotifications({ userId: inputUserId.trim(), limit: 50 }))
    }
  }

  const handleMarkAsRead = (notificationId: string) => {
    dispatch(markAsRead(notificationId))
  }

  const getStatusBadge = (status: string) => {
    const statusColors = {
      sent: 'bg-green-100 text-green-800',
      pending: 'bg-yellow-100 text-yellow-800',
      failed: 'bg-red-100 text-red-800',
    }
    return statusColors[status.toLowerCase() as keyof typeof statusColors] || 'bg-gray-100 text-gray-800'
  }

  const getChannelIcon = (channel: string) => {
    const icons = {
      email: '📧',
      console: '💬',
      sms: '📱',
      push: '🔔',
      in_app: '🔔',
    }
    return icons[channel.toLowerCase() as keyof typeof icons] || '📬'
  }

  const getNotificationTitle = (notification: Notification): string => {
    if (notification.payload?.title) {
      return notification.payload.title
    }
    const titles: Record<string, string> = {
      'user.registered': 'Account Created',
      'workout.created': 'Workout Created',
      'workout.finished': 'Workout Completed',
      'workout.recorded': 'Workout Recorded',
      'event.joined': 'Challenge Joined',
      'challenge.approved': 'Challenge Approved',
      'challenge.rejected': 'Challenge Rejected',
      'achievement.unlocked': 'Achievement Unlocked!',
    }
    return titles[notification.event_type] || 'New Notification'
  }

  const getNotificationMessage = (notification: Notification): string => {
    if (notification.payload?.message) {
      return notification.payload.message
    }
    if (notification.payload?.body) {
      return notification.payload.body
    }
    const messages: Record<string, string> = {
      'user.registered': 'Your account has been successfully created!',
      'workout.created': 'Your workout plan has been created! Start tracking your progress.',
      'workout.finished': 'Congratulations! You\'ve completed your workout.',
      'event.joined': 'Challenge joined',
      'challenge.approved': 'Your challenge participation has been approved!',
      'challenge.rejected': 'Your challenge participation has been rejected.',
    }
    return messages[notification.event_type] || 'You have a new notification'
  }

  const filteredNotifications = notifications.filter((notif) => {
    const statusMatch = filterStatus === 'all' || notif.status.toLowerCase() === filterStatus.toLowerCase()
    const channelMatch = filterChannel === 'all' || notif.channel.toLowerCase() === filterChannel.toLowerCase()
    return statusMatch && channelMatch
  })

  const statusCounts = {
    all: notifications.length,
    sent: notifications.filter((n) => n.status.toLowerCase() === 'sent').length,
    pending: notifications.filter((n) => n.status.toLowerCase() === 'pending').length,
    failed: notifications.filter((n) => n.status.toLowerCase() === 'failed').length,
  }

  const channelCounts = {
    all: notifications.length,
    email: notifications.filter((n) => n.channel.toLowerCase() === 'email').length,
    console: notifications.filter((n) => n.channel.toLowerCase() === 'console').length,
    in_app: notifications.filter((n) => n.channel.toLowerCase() === 'in_app').length,
  }

  return (
    <Card
      title="Notifications"
      subtitle={
        currentUserId
          ? `${notifications.length} notifications for ${currentUserId}${unreadCount > 0 ? ` (${unreadCount} unread)` : ''}`
          : 'Enter a user ID to view notifications'
      }
    >
      {/* User ID Input */}
      {!userId && (
        <div className="mb-6 flex gap-2">
          <Input
            placeholder="Enter user ID (e.g., user-123)"
            value={inputUserId}
            onChange={(e) => setInputUserId(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleFetch()}
            className="flex-1"
          />
          <Button
            variant="primary"
            onClick={handleFetch}
            disabled={!inputUserId.trim() || loading}
            isLoading={loading}
          >
            Load Notifications
          </Button>
        </div>
      )}

      {/* Filters */}
      {showFilter && notifications.length > 0 && (
        <div className="mb-6 space-y-4">
          {/* Status Filter */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Filter by Status</label>
            <div className="flex flex-wrap gap-2">
              {(['all', 'sent', 'pending', 'failed'] as const).map((status) => (
                <button
                  key={status}
                  onClick={() => setFilterStatus(status)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    filterStatus === status
                      ? 'bg-primary-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  {status.charAt(0).toUpperCase() + status.slice(1)} ({statusCounts[status]})
                </button>
              ))}
            </div>
          </div>

          {/* Channel Filter */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Filter by Channel</label>
            <div className="flex flex-wrap gap-2">
              {(['all', 'email', 'console', 'in_app'] as const).map((channel) => (
                <button
                  key={channel}
                  onClick={() => setFilterChannel(channel)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    filterChannel === channel
                      ? 'bg-primary-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  {channel.charAt(0).toUpperCase() + channel.slice(1)} ({channelCounts[channel]})
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Loading State */}
      {loading && notifications.length === 0 && (
        <div className="flex justify-center items-center py-12">
          <Spinner size="lg" />
        </div>
      )}

      {/* Error State */}
      {error && (
        <Alert variant="error">
          <p>{error}</p>
          {!userId && (
            <Button
              variant="outline"
              size="sm"
              onClick={handleFetch}
              className="mt-2"
            >
              Try Again
            </Button>
          )}
        </Alert>
      )}

      {/* Empty State */}
      {!loading && notifications.length === 0 && currentUserId && (
        <div className="text-center py-12">
          <p className="text-gray-500">No notifications found for this user.</p>
          <p className="text-sm text-gray-400 mt-2">Notifications will appear here when events occur!</p>
        </div>
      )}

      {/* Notifications List */}
      {!loading && filteredNotifications.length > 0 && (
        <div className="space-y-3">
          {filteredNotifications.map((notification: Notification) => (
            <div
              key={notification.notification_id}
              className={`border rounded-lg p-4 transition-all ${
                notification.status === 'sent'
                  ? 'bg-white border-gray-200 hover:border-primary-300 hover:shadow-md'
                  : notification.status === 'pending'
                  ? 'bg-yellow-50 border-yellow-200'
                  : 'bg-red-50 border-red-200'
              }`}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2">
                    <span className="text-xl">{getChannelIcon(notification.channel)}</span>
                    <h3 className="font-semibold text-gray-900">
                      {getNotificationTitle(notification)}
                    </h3>
                    <Badge className={getStatusBadge(notification.status)} size="sm">
                      {notification.status}
                    </Badge>
                  </div>
                  
                  <p className="text-sm text-gray-600 mb-3">
                    {getNotificationMessage(notification)}
                  </p>
                  
                  <div className="flex items-center gap-4 text-xs text-gray-500">
                    <span>Channel: {notification.channel}</span>
                    <span>•</span>
                    <span>Event: {notification.event_type}</span>
                    <span>•</span>
                    <span>{new Date(notification.created_at).toLocaleString()}</span>
                  </div>
                </div>
                
                {notification.status === 'sent' && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleMarkAsRead(notification.notification_id)}
                  >
                    Mark Read
                  </Button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Summary Stats */}
      {notifications.length > 0 && (
        <div className="mt-6 pt-6 border-t border-gray-200">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="text-center">
              <p className="text-2xl font-bold text-gray-900">{notifications.length}</p>
              <p className="text-sm text-gray-500">Total</p>
            </div>
            <div className="text-center">
              <p className="text-2xl font-bold text-green-600">{statusCounts.sent}</p>
              <p className="text-sm text-gray-500">Sent</p>
            </div>
            <div className="text-center">
              <p className="text-2xl font-bold text-yellow-600">{statusCounts.pending}</p>
              <p className="text-sm text-gray-500">Pending</p>
            </div>
            <div className="text-center">
              <p className="text-2xl font-bold text-red-600">{statusCounts.failed}</p>
              <p className="text-sm text-gray-500">Failed</p>
            </div>
          </div>
        </div>
      )}
    </Card>
  )
}

export default NotificationCenter

