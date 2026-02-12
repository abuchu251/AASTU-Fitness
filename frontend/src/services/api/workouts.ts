import { workoutClient } from './client'
import { 
  WorkoutSubmission, 
  WorkoutSubmissionResponse, 
  WorkoutRecord,
  ApprovalRequest,
  RejectionRequest,
  ApprovalResponse,
  CreateWorkoutRequest,
  UpdateProgressRequest
} from '@/types/workout'

export const workoutApi = {
  /**
   * Submit a workout to the workout ingest service
   * @param data Workout submission data
   * @returns Workout submission response with workoutId
   */
  submitWorkout: async (data: WorkoutSubmission): Promise<WorkoutSubmissionResponse> => {
    const response = await workoutClient.post<WorkoutSubmissionResponse>(
      '/api/v1/workouts/submit',
      data
    )
    return response.data
  },

  /**
   * Create a new workout plan
   * @param data Workout creation data
   * @returns Workout creation response with workoutId
   */
  createWorkout: async (data: CreateWorkoutRequest): Promise<{ workoutId: string; status: string; message: string }> => {
    const response = await workoutClient.post<{ workoutId: string; status: string; message: string }>(
      '/api/v1/workouts/create',
      data
    )
    return response.data
  },

  /**
   * Update workout progress
   * @param workoutId Workout ID
   * @param data Progress update data
   * @returns Update response
   */
  updateProgress: async (workoutId: string, data: UpdateProgressRequest): Promise<{ workoutId: string; status: string; message: string }> => {
    const response = await workoutClient.post<{ workoutId: string; status: string; message: string }>(
      `/api/v1/workouts/${workoutId}/update-progress`,
      data
    )
    return response.data
  },

  /**
   * Finish a workout
   * @param workoutId Workout ID
   * @returns Finish response
   */
  finishWorkout: async (workoutId: string): Promise<{ workoutId: string; status: string; message: string }> => {
    const response = await workoutClient.post<{ workoutId: string; status: string; message: string }>(
      `/api/v1/workouts/${workoutId}/finish`
    )
    return response.data
  },

  /**
   * Get list of workouts
   * @param userId Optional user ID to filter by
   * @param status Optional status filter ('planned', 'in_progress', 'completed')
   * @param limit Maximum number of workouts to return (default: 50)
   * @returns List of workout records
   */
  getWorkouts: async (userId?: string, status?: string, limit: number = 50): Promise<WorkoutRecord[]> => {
    const params = new URLSearchParams()
    if (userId) params.append('userId', userId)
    if (status) params.append('status', status)
    params.append('limit', limit.toString())
    
    const response = await workoutClient.get<WorkoutRecord[]>(`/api/v1/workouts?${params.toString()}`)
    return response.data
  },

  /**
   * Get pending workouts for HR approval
   * @param limit Maximum number of workouts to return (default: 50)
   * @returns List of pending workout records
   */
  getPendingWorkouts: async (limit: number = 50): Promise<WorkoutRecord[]> => {
    const params = new URLSearchParams()
    params.append('limit', limit.toString())
    
    const response = await workoutClient.get<WorkoutRecord[]>(`/api/v1/workouts/pending?${params.toString()}`)
    return response.data
  },

  /**
   * Approve a pending workout (HR only)
   * @param workoutId Workout ID to approve
   * @param approvedBy HR admin user ID
   * @returns Approval response
   */
  approveWorkout: async (workoutId: string, approvedBy: string): Promise<ApprovalResponse> => {
    const response = await workoutClient.post<ApprovalResponse>(
      `/api/v1/workouts/${workoutId}/approve`,
      { approved_by: approvedBy } as ApprovalRequest
    )
    return response.data
  },

  /**
   * Reject a pending workout (HR only)
   * @param workoutId Workout ID to reject
   * @param rejectedBy HR admin user ID
   * @param rejectionReason Reason for rejection
   * @returns Rejection response
   */
  rejectWorkout: async (
    workoutId: string, 
    rejectedBy: string, 
    rejectionReason: string
  ): Promise<ApprovalResponse> => {
    const response = await workoutClient.post<ApprovalResponse>(
      `/api/v1/workouts/${workoutId}/reject`,
      { rejected_by: rejectedBy, rejection_reason: rejectionReason } as RejectionRequest
    )
    return response.data
  },

  /**
   * Health check endpoint
   * @returns Service health status
   */
  healthCheck: async (): Promise<{ status: string; service: string }> => {
    const response = await workoutClient.get<{ status: string; service: string }>('/health')
    return response.data
  },
}
