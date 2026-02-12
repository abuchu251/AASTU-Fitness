import { leaderboardClient } from './client'
import { LeaderboardEntry } from '@/types/leaderboard'

export const leaderboardApi = {
  /**
   * Get top N users from the leaderboard (global or event-scoped)
   * @param limit Number of top users to return (1-100, default: 10)
   * @param eventId Optional event ID for event-scoped leaderboard
   * @returns List of leaderboard entries ordered by total_points DESC
   */
  getTopUsers: async (limit: number = 10, eventId?: string): Promise<LeaderboardEntry[]> => {
    const params: { n: number; event_id?: string } = { n: limit }
    if (eventId) {
      params.event_id = eventId
    }
    
    const response = await leaderboardClient.get<LeaderboardEntry[]>(
      '/api/v1/leaderboard/top',
      { params }
    )
    return response.data
  },

  /**
   * Health check endpoint
   * @returns Service health status
   */
  healthCheck: async (): Promise<{ status: string; service: string }> => {
    const response = await leaderboardClient.get<{ status: string; service: string }>('/health')
    return response.data
  },
}
