/**
 * Achievement record from backend API
 */
export interface Achievement {
  achievement_id: string
  user_id: string
  type: string
  level: string
  points: number
  reason: string | null
  created_at: string
}

/**
 * Achievement levels
 */
export type AchievementLevel = 'bronze' | 'silver' | 'gold' | 'platinum'

/**
 * Achievement types (examples based on backend logic)
 */
export type AchievementType = 'first_5k' | 'first_workout' | 'distance_milestone' | 'consistency_streak' | string

/**
 * Achievement with computed display properties
 */
export interface AchievementDisplay extends Achievement {
  displayName?: string
  icon?: string
  color?: string
}

