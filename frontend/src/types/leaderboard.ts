/**
 * Leaderboard entry from backend API
 */
export interface LeaderboardEntry {
  user_id: string
  total_points: number
  rank: number | null
}

/**
 * Leaderboard entry with display properties
 */
export interface LeaderboardEntryDisplay extends LeaderboardEntry {
  displayName?: string
  avatar?: string
  badge?: string
}

/**
 * Leaderboard filter options
 */
export interface LeaderboardFilters {
  limit?: number
  minPoints?: number
  maxPoints?: number
}

