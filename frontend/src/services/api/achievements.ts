import { achievementClient } from './client'
import { Achievement } from '@/types/achievement'

export const achievementApi = {
  /**
   * Get all achievements for a specific user
   * @param userId User ID to query achievements for
   * @returns List of achievements for the user
   */
  getUserAchievements: async (userId: string): Promise<Achievement[]> => {
    const response = await achievementClient.get<Achievement[]>(
      `/api/v1/achievements/${userId}`
    )
    return response.data
  },

  /**
   * Health check endpoint
   * @returns Service health status
   */
  healthCheck: async (): Promise<{ status: string; service: string }> => {
    const response = await achievementClient.get<{ status: string; service: string }>('/health')
    return response.data
  },
}
