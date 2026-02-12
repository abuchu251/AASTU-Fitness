/**
 * Polling fallback for real-time updates when WebSocket is not available
 * This can be used as an alternative to WebSocket for real-time updates
 */

import { store } from '@/store/store'
import { fetchLeaderboard } from '@/store/slices/leaderboardSlice'
import { fetchAchievements } from '@/store/slices/achievementsSlice'
import { fetchNotifications } from '@/store/slices/notificationsSlice'

export interface PollingOptions {
  leaderboard?: {
    enabled: boolean
    interval: number // milliseconds
    limit?: number
  }
  achievements?: {
    enabled: boolean
    interval: number
    userId?: string
  }
  notifications?: {
    enabled: boolean
    interval: number
    userId?: string
  }
}

class PollingManager {
  private intervals: Map<string, ReturnType<typeof setInterval>> = new Map()
  private options: PollingOptions

  constructor(options: PollingOptions = {}) {
    this.options = {
      leaderboard: { enabled: false, interval: 5000, ...options.leaderboard },
      achievements: { enabled: false, interval: 10000, ...options.achievements },
      notifications: { enabled: false, interval: 5000, ...options.notifications },
    }
  }

  startPolling(): void {
    if (this.options.leaderboard?.enabled) {
      this.startLeaderboardPolling()
    }

    if (this.options.achievements?.enabled && this.options.achievements.userId) {
      this.startAchievementsPolling()
    }

    if (this.options.notifications?.enabled && this.options.notifications.userId) {
      this.startNotificationsPolling()
    }
  }

  stopPolling(): void {
    this.intervals.forEach((interval) => clearInterval(interval))
    this.intervals.clear()
  }

  private startLeaderboardPolling(): void {
    const key = 'leaderboard'
    const limit = this.options.leaderboard?.limit || 10

    // Initial fetch
    store.dispatch(fetchLeaderboard(limit))

    // Set up interval
    const interval = setInterval(() => {
      store.dispatch(fetchLeaderboard(limit))
    }, this.options.leaderboard!.interval)

    this.intervals.set(key, interval)
  }

  private startAchievementsPolling(): void {
    const key = 'achievements'
    const userId = this.options.achievements!.userId!

    // Initial fetch
    store.dispatch(fetchAchievements(userId))

    // Set up interval
    const interval = setInterval(() => {
      store.dispatch(fetchAchievements(userId))
    }, this.options.achievements!.interval)

    this.intervals.set(key, interval)
  }

  private startNotificationsPolling(): void {
    const key = 'notifications'
    const userId = this.options.notifications!.userId!

    // Initial fetch
    store.dispatch(fetchNotifications({ userId, limit: 50 }))

    // Set up interval
    const interval = setInterval(() => {
      store.dispatch(fetchNotifications({ userId, limit: 50 }))
    }, this.options.notifications!.interval)

    this.intervals.set(key, interval)
  }

  updateOptions(options: Partial<PollingOptions>): void {
    this.stopPolling()
    this.options = { ...this.options, ...options }
    this.startPolling()
  }
}

// Create singleton instance
export const pollingManager = new PollingManager()

export default pollingManager

