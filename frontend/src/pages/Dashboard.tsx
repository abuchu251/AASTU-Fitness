import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import { useAppDispatch, useAppSelector } from '@/store/hooks'
import { fetchLeaderboard } from '@/store/slices/leaderboardSlice'
import { fetchAchievements } from '@/store/slices/achievementsSlice'
import { fetchNotifications } from '@/store/slices/notificationsSlice'
import { Card, Spinner, Button, StatsTile } from '@/components/common'
import LeaderboardCard from '@/features/leaderboard/LeaderboardCard'
import type { Achievement } from '@/types/achievement'

const Dashboard = () => {
  const dispatch = useAppDispatch()
  const { user } = useAppSelector((state) => state.auth)
  const userId = user?.user_id || ''
  
  const { entries: leaderboardEntries } = useAppSelector(
    (state) => state.leaderboard
  )
  const { achievements } = useAppSelector(
    (state) => state.achievements
  )
  const { notifications, unreadCount, loading: notificationsLoading } = useAppSelector(
    (state) => state.notifications
  )
  const websocketState = useAppSelector((state) => state.websocket)
  const connected = websocketState.connected
  
  // Debug log in development
  useEffect(() => {
    if (import.meta.env.DEV) {
      console.log('[Dashboard] WebSocket state:', websocketState)
    }
  }, [websocketState])

  useEffect(() => {
    if (userId) {
      // Fetch initial data
      dispatch(fetchLeaderboard(10))
      dispatch(fetchAchievements(userId))
      dispatch(fetchNotifications({ userId, limit: 10 }))
    }
  }, [dispatch, userId])

  const totalPoints = achievements.reduce((sum, ach) => sum + ach.points, 0)
  const goldAchievements = achievements.filter((a) => a.level.toLowerCase() === 'gold').length
  const recentAchievements = achievements.slice(0, 3)

  return (
    <div className="space-y-6">
      {/* Hero Welcome Section */}
      <div className="bg-secondary rounded-lg p-8 text-white relative overflow-hidden">
        <div className="relative z-10">
          <h1 className="text-4xl font-bold mb-2">
            Welcome back{user?.name ? `, ${user.name.split(' ')[0]}` : ''}!
          </h1>
          <p className="text-textSecondary text-lg">
            Stay active, stay sharp. Track your workouts, earn achievements, and compete on the leaderboard.
          </p>
          <div className="mt-6 flex items-center space-x-6">
            <div className="flex items-center space-x-2">
              <div className={`w-2 h-2 rounded-full ${connected ? 'bg-graphGreen' : 'bg-textSecondary'}`} />
              <span className="text-sm text-textSecondary">
                {connected ? 'Real-time updates active' : 'Real-time updates offline'}
              </span>
            </div>
          </div>
        </div>
        {/* Neon accent line */}
        <div className="absolute bottom-0 left-0 right-0 h-1 bg-primary"></div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatsTile
          label="Total Points"
          value={totalPoints}
          icon={<span className="text-2xl">🏆</span>}
          accentColor="primary"
        />
        <StatsTile
          label="Achievements"
          value={achievements.length}
          icon={<span className="text-2xl">⭐</span>}
          accentColor="green"
        />
        <StatsTile
          label="Gold Badges"
          value={goldAchievements}
          icon={<span className="text-2xl">🥇</span>}
          accentColor="blue"
        />
        <StatsTile
          label="Leaderboard Rank"
          value={leaderboardEntries.find((e) => e.user_id === userId)?.rank || '-'}
          icon={<span className="text-2xl">📊</span>}
          accentColor="primary"
        />
      </div>

      {/* Quick Actions */}
      <Card title="Quick Actions" subtitle="Get started with your fitness journey">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Link to="/workouts">
            <Button variant="primary" fullWidth size="lg">
              🏋️ Submit Workout
            </Button>
          </Link>
          <Link to="/leaderboard">
            <Button variant="outline" fullWidth size="lg">
              🏆 View Leaderboard
            </Button>
          </Link>
          <Link to="/achievements">
            <Button variant="outline" fullWidth size="lg">
              ⭐ View Achievements
            </Button>
          </Link>
        </div>
      </Card>

      {/* Recent Achievements */}
      {recentAchievements.length > 0 && (
        <Card title="Recent Achievements" subtitle="Your latest accomplishments">
          <div className="space-y-3">
            {recentAchievements.map((achievement: Achievement) => (
              <div
                key={achievement.achievement_id}
                className="flex items-center justify-between p-4 bg-surfaceAlt rounded-lg border border-border hover:border-primary transition-colors"
              >
                <div className="flex items-center space-x-4">
                  <div className="w-12 h-12 bg-primary rounded-lg flex items-center justify-center">
                    <span className="text-2xl">
                      {achievement.level.toLowerCase() === 'gold' ? '🥇' : 
                       achievement.level.toLowerCase() === 'silver' ? '🥈' : 
                       achievement.level.toLowerCase() === 'bronze' ? '🥉' : '🏅'}
                    </span>
                  </div>
                  <div>
                    <p className="font-semibold text-textPrimary">
                      {achievement.type.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase())}
                    </p>
                    <p className="text-sm text-textSecondary">{achievement.reason || 'Achievement unlocked'}</p>
                  </div>
                </div>
                <div className="bg-primary text-secondary px-3 py-1 rounded-md font-bold">
                  +{achievement.points} pts
                </div>
              </div>
            ))}
          </div>
          <div className="mt-4">
            <Link to="/achievements">
              <Button variant="ghost" fullWidth>
                View All Achievements →
              </Button>
            </Link>
          </div>
        </Card>
      )}

      {/* Top Leaderboard Preview */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <LeaderboardCard limit={5} />
        
        {/* Recent Notifications */}
        <Card
          title="Recent Notifications"
          subtitle={unreadCount > 0 ? `${unreadCount} unread` : undefined}
          headerActions={
            <Link to="/notifications">
              <Button variant="ghost" size="sm">
                View All →
              </Button>
            </Link>
          }
        >
          {notificationsLoading ? (
            <div className="flex justify-center py-8">
              <Spinner />
            </div>
          ) : notifications.length === 0 ? (
            <div className="text-center py-8 text-textSecondary">
              <p>No notifications yet</p>
            </div>
          ) : (
            <div className="space-y-3">
              {notifications.slice(0, 5).map((notification) => (
                <div
                  key={notification.notification_id}
                  className="p-4 bg-surfaceAlt rounded-lg border border-border hover:border-primary transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <p className="font-semibold text-textPrimary">
                        {notification.payload?.title || 'New Notification'}
                      </p>
                      <p className="text-textSecondary mt-1 text-sm">
                        {notification.payload?.message || notification.payload?.body || 'You have a new update'}
                      </p>
                      <p className="text-xs text-textSecondary mt-2">
                        {new Date(notification.created_at).toLocaleString()}
                      </p>
                    </div>
                    <div className={`px-2 py-1 rounded-md text-xs font-semibold ${
                      notification.status === 'sent'
                        ? 'bg-success/20 text-success'
                        : notification.status === 'pending'
                        ? 'bg-warning/20 text-warning'
                        : 'bg-danger/20 text-danger'
                    }`}>
                      {notification.status}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}

export default Dashboard
