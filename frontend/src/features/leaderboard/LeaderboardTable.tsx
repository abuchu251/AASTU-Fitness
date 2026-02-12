import { useEffect, useState } from 'react'
import { useAppDispatch, useAppSelector } from '@/store/hooks'
import { fetchLeaderboard } from '@/store/slices/leaderboardSlice'
import { Spinner, Alert } from '@/components/common'
import { API_URLS } from '@/services/api/client'

interface LeaderboardTableProps {
  limit?: number
}

interface UserNameMap {
  [userId: string]: string
}

const LeaderboardTable = ({ limit = 10 }: LeaderboardTableProps) => {
  const dispatch = useAppDispatch()
  const { entries, loading, error } = useAppSelector((state) => state.leaderboard)
  const [userNames, setUserNames] = useState<UserNameMap>({})

  useEffect(() => {
    dispatch(fetchLeaderboard(limit))
  }, [dispatch, limit])

  // Fetch user names for all entries
  useEffect(() => {
    const fetchUserNames = async () => {
      if (entries.length === 0) return
      
      const token = localStorage.getItem('auth_token')
      if (!token) return

      const newNames: UserNameMap = {}
      
      for (const entry of entries) {
        if (userNames[entry.user_id]) continue // Skip if already fetched
        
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

  if (loading) {
    return (
      <div className="flex justify-center py-12">
        <Spinner />
      </div>
    )
  }

  if (error) {
    return <Alert variant="error">{error}</Alert>
  }

  if (entries.length === 0) {
    return (
      <div className="text-center py-12">
        <p className="text-textSecondary text-lg">No leaderboard entries yet.</p>
      </div>
    )
  }

  const tableData = entries.map((entry) => ({
    rank: entry.rank || '-',
    user: userNames[entry.user_id] || entry.user_id,
    points: entry.total_points,
  }))

  return (
    <div className="bg-surface rounded-lg border border-border overflow-hidden">
      <table className="min-w-full divide-y divide-border">
        <thead className="bg-surfaceAlt">
          <tr>
            <th className="px-6 py-3 text-left text-xs font-semibold text-textSecondary uppercase tracking-wider">
              Rank
            </th>
            <th className="px-6 py-3 text-left text-xs font-semibold text-textSecondary uppercase tracking-wider">
              User
            </th>
            <th className="px-6 py-3 text-left text-xs font-semibold text-textSecondary uppercase tracking-wider">
              Points
            </th>
          </tr>
        </thead>
        <tbody className="bg-surface divide-y divide-border">
          {tableData.map((row, index) => (
            <tr key={index} className="hover:bg-surfaceAlt transition-colors">
              <td className="px-6 py-4 whitespace-nowrap text-sm font-semibold text-textPrimary">
                {row.rank}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-textSecondary">
                {row.user}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm font-semibold text-textPrimary">
                {row.points}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default LeaderboardTable
