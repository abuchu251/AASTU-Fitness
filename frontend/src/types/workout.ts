/**
 * Workout category types
 */
export type WorkoutCategory = 'personal' | 'challenge'

/**
 * Workout submission request payload
 */
export interface WorkoutSubmission {
  userId: string
  type: string
  duration: number
  distance: number
  calories: number
  eventId?: string  // Optional: Link to event/challenge
  category?: WorkoutCategory  // 'personal' (no approval) or 'challenge' (requires approval)
}

/**
 * Workout submission response from backend
 */
export interface WorkoutSubmissionResponse {
  status: 'pending' | 'approved' | 'rejected' | 'error'
  workoutId: string
  message: string
}

/**
 * Workout types available in the system
 */
export type WorkoutType = 'running' | 'cycling' | 'swimming' | 'weightlifting' | 'walking' | 'yoga' | 'other'

/**
 * Workout status types
 */
export type WorkoutStatus = 'planned' | 'in_progress' | 'completed' | 'pending' | 'approved' | 'rejected'

/**
 * Workout record stored in database
 */
export interface WorkoutRecord {
  workout_id: string
  user_id: string
  type: string
  // Final/completed values
  duration?: number | null
  distance?: number | null
  calories?: number | null
  // Target/goal fields
  target_distance?: number | null
  target_duration?: number | null
  target_calories?: number | null
  target_date?: string | null
  // Progress tracking
  current_distance?: number | null
  current_calories?: number | null
  // Notes
  notes?: string | null
  created_at: string
  status?: WorkoutStatus
  category?: WorkoutCategory
  event_id?: string
  approved_by?: string
  approved_at?: string
  rejection_reason?: string
}

/**
 * Create workout request
 */
export interface CreateWorkoutRequest {
  type: string
  target_distance?: number
  target_duration?: number
  target_calories?: number
  target_date?: string
  notes?: string
  eventId?: string
  category?: WorkoutCategory
}

/**
 * Update progress request
 */
export interface UpdateProgressRequest {
  current_distance?: number
  current_calories?: number
  notes?: string
}

/**
 * Approval request payload
 */
export interface ApprovalRequest {
  approved_by: string
}

/**
 * Rejection request payload
 */
export interface RejectionRequest {
  rejected_by: string
  rejection_reason: string
}

/**
 * Approval/Rejection response
 */
export interface ApprovalResponse {
  status: 'approved' | 'rejected'
  workoutId: string
  message: string
  approved_by?: string
  approved_at?: string
  rejection_reason?: string
}

