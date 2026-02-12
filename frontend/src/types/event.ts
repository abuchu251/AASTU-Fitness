/**
 * Event/Challenge types for corporate fitness platform
 */

export type EventStatus = 'draft' | 'active' | 'completed' | 'cancelled'
export type EventType = 'individual' | 'team' | 'both'
export type EventCategory = 'event' | 'challenge'  // 'event' = competition, 'challenge' = company challenge

/**
 * Event/Challenge model
 */
export interface Event {
  event_id: string
  name: string
  description?: string
  created_by?: string
  start_date?: string
  end_date?: string
  status: EventStatus
  type: EventType
  event_category?: EventCategory  // 'event' (competition) or 'challenge' (company challenge)
  rules?: Record<string, any>  // Achievement rules, scoring, auto-approval thresholds, etc.
  auto_approval_enabled?: boolean  // Enable auto-approval for qualifying workouts
  created_at: string
  participant_count?: number
}

/**
 * Event creation request
 * Note: created_by is extracted from JWT token on the backend
 */
export interface EventCreateRequest {
  name: string
  description?: string
  start_date?: string
  end_date?: string
  type?: EventType
  event_category?: EventCategory  // 'event' (competition) or 'challenge' (company challenge)
  rules?: Record<string, any>  // Can include auto_approval_thresholds
  auto_approval_enabled?: boolean  // Enable auto-approval for qualifying workouts
}

/**
 * Event update request
 */
export interface EventUpdateRequest {
  name?: string
  description?: string
  start_date?: string
  end_date?: string
  status?: EventStatus
  type?: EventType
  rules?: Record<string, any>  // Can include auto_approval_thresholds
  auto_approval_enabled?: boolean  // Enable auto-approval for qualifying workouts
}

/**
 * Join event request
 */
export interface JoinEventRequest {
  user_id: string
  team_id?: string  // Optional, for team events
}

/**
 * Event participant
 */
export interface EventParticipant {
  participant_id: string
  event_id: string
  user_id: string
  team_id?: string
  joined_at: string
  status: 'active' | 'withdrawn'
  position?: number  // Ranking position (1-10)
  points?: number  // Points awarded (1st=10, 2nd=9, ..., 10th=1)
  ranked_at?: string  // When participant was ranked
}

/**
 * Ranking request for competitive events
 */
export interface RankParticipantRequest {
  position: number  // 1-10
  user_id: string
}

export interface UpdateRankingsRequest {
  rankings: RankParticipantRequest[]
}

/**
 * Event leaderboard entry
 */
export interface EventLeaderboardEntry {
  user_id: string
  position?: number
  points?: number
  ranked_at?: string
}
