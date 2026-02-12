import { useEffect, useState } from 'react'
import { useAppDispatch, useAppSelector } from '@/store/hooks'
import { fetchLeaderboard } from '@/store/slices/leaderboardSlice'
import { Card, Spinner, Alert } from '@/components/common'
import { API_URLS } from '@/services/api/client'
import type { LeaderboardEntry } from '@/types/leaderboard'

interface LeaderboardCardProps {
  limit?: number
}

interface UserNameMap {
  [userId: string]: string
}

const LeaderboardCard = ({ limit = 10 }: LeaderboardCardProps) => {
  const dispatch = useAppDispatch()
  const { entries, loading, error } = useAppSelector((state) => state.leaderboard)
  const [userNames, setUserNames] = useState<UserNameMap>({})

  useEffect(() => {
    dispatch(fetchLeaderboard(limit))
  }, [dispatch, limit])

  // Fetch user names
  useEffect(() => {
    const fetchUserNames = async () => {
      if (entries.length === 0) return
      
      const newNames: UserNameMap = {}
      
      for (const entry of entries) {
        if (userNames[entry.user_id]) continue
        
        try {
          const response = await fetch(
            `${API_URLS.auth}/api/v1/auth/users/${entry.user_id}/public`
          )
          if (response.ok) {
            const userData = await response.json()
            newNames[entry.user_id] = userData.name || userData.email || entry.user_id
          } else {
            newNames[entry.user_id] = entry.user_id
          }
        } catch {
          newNames[entry.user_id] = entry.user_id
        }
      }
      
      if (Object.keys(newNames).length > 0) {
        setUserNames(prev => ({ ...prev, ...newNames }))
      }
    }

    fetchUserNames()
  }, [entries])

  const getRankIcon = (rank: number | null) => {
    if (!rank) return '🏅'
    if (rank === 1) return '🥇'
    if (rank === 2) return '🥈'
    if (rank === 3) return '🥉'
    return `#${rank}`
  }

  const getRankColor = (rank: number | null) => {
    if (!rank) return 'bg-surfaceAlt border-border'
    if (rank === 1) return 'bg-primary/20 border-primary'
    if (rank === 2) return 'bg-surfaceAlt border-border'
    if (rank === 3) return 'bg-warning/20 border-warning'
    return 'bg-surface border-border'
  }

  if (loading && entries.length === 0) {
    return (
      <Card title="Leaderboard">
        <div className="flex justify-center items-center py-12">
          <Spinner size="lg" />
        </div>
      </Card>
    )
  }

  if (error) {
    return (
      <Card title="Leaderboard">
        <Alert variant="error">{error}</Alert>
      </Card>
    )
  }

  if (entries.length === 0) {
    return (
      <Card title="Leaderboard">
        <div className="text-center py-12">
          <p className="text-gray-500">No leaderboard entries yet.</p>
          <p className="text-sm text-gray-400 mt-2">Submit a workout to get started!</p>
        </div>
      </Card>
    )
  }

  return (
    <Card title="Top Performers" subtitle={`Top ${limit} users`}>
      <div className="space-y-3">
        {entries.map((entry: LeaderboardEntry) => (
          <div
            key={entry.user_id}
            className={`flex items-center justify-between p-4 rounded-lg border ${getRankColor(entry.rank)}`}
          >
            <div className="flex items-center space-x-4">
              <div className="text-2xl font-bold text-gray-400 w-8 text-center">
                {getRankIcon(entry.rank)}
              </div>
              <div>
                <p className="font-semibold text-textPrimary">{userNames[entry.user_id] || entry.user_id}</p>
                {entry.rank && (
                  <p className="text-xs text-textSecondary">Rank #{entry.rank}</p>
                )}
              </div>
            </div>
            <div className="text-right">
              <p className="text-lg font-bold text-primary-600">
                {entry.total_points.toLocaleString()}
              </p>
              <p className="text-xs text-gray-500">points</p>
            </div>
          </div>
        ))}
      </div>
    </Card>
  )
}

export default LeaderboardCard

