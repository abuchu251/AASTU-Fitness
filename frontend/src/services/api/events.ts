import { workoutClient } from './client'
import { 
  Event, 
  EventCreateRequest, 
  EventUpdateRequest, 
  JoinEventRequest,
  UpdateRankingsRequest,
  EventLeaderboardEntry
} from '@/types/event'

export const eventApi = {
  /**
   * Create a new event/challenge (HR only)
   * @param data Event creation data
   * @returns Created event
   */
  createEvent: async (data: EventCreateRequest): Promise<Event> => {
    const response = await workoutClient.post<Event>('/api/v1/events', data)
    return response.data
  },

  /**
   * Get list of events
   * @param status Optional filter by status
   * @param eventCategory Optional filter by category ('event' or 'challenge')
   * @param limit Maximum number of events to return
   * @returns List of events
   */
  getEvents: async (status?: string, limit: number = 50, eventCategory?: string): Promise<Event[]> => {
    const params = new URLSearchParams()
    if (status) params.append('status', status)
    if (eventCategory) params.append('event_category', eventCategory)
    params.append('limit', limit.toString())
    
    const response = await workoutClient.get<Event[]>(`/api/v1/events?${params.toString()}`)
    return response.data
  },

  /**
   * Get event details by ID
   * @param eventId Event ID
   * @returns Event details
   */
  getEvent: async (eventId: string): Promise<Event> => {
    const response = await workoutClient.get<Event>(`/api/v1/events/${eventId}`)
    return response.data
  },

  /**
   * Update event (HR only)
   * @param eventId Event ID
   * @param data Event update data
   * @returns Updated event
   */
  updateEvent: async (eventId: string, data: EventUpdateRequest): Promise<Event> => {
    const response = await workoutClient.put<Event>(`/api/v1/events/${eventId}`, data)
    return response.data
  },

  /**
   * Join an event
   * @param eventId Event ID
   * @param data Join request data
   * @returns Success response
   */
  joinEvent: async (eventId: string, data: JoinEventRequest): Promise<{ status: string; message: string; participant_id: string }> => {
    const response = await workoutClient.post(`/api/v1/events/${eventId}/join`, data)
    return response.data
  },

  /**
   * Leave an event
   * @param eventId Event ID
   * @param userId User ID leaving the event
   * @returns Success response
   */
  leaveEvent: async (eventId: string, userId: string): Promise<{ status: string; message: string }> => {
    const response = await workoutClient.post(`/api/v1/events/${eventId}/leave`, { user_id: userId })
    return response.data
  },

  /**
   * Check if current user has joined an event
   * @param eventId Event ID
   * @returns Object with joined status
   */
  checkUserJoined: async (eventId: string): Promise<{ joined: boolean }> => {
    const response = await workoutClient.get(`/api/v1/events/${eventId}/check-join`)
    return response.data
  },

  /**
   * Get event participants with pending workouts (HR only)
   * @param eventId Event ID
   * @returns List of participants with pending workout info
   */
  getEventParticipants: async (eventId: string): Promise<any[]> => {
    const response = await workoutClient.get(`/api/v1/events/${eventId}/participants`)
    return response.data
  },

  /**
   * Approve participant's challenge participation (HR only)
   * @param eventId Event ID
   * @param userId User ID of participant
   * @returns Success response
   */
  approveParticipant: async (eventId: string, userId: string): Promise<{ status: string; message: string; approved_count: number }> => {
    const response = await workoutClient.post(`/api/v1/events/${eventId}/participants/${userId}/approve`)
    return response.data
  },

  /**
   * Reject participant's challenge participation (HR only)
   * @param eventId Event ID
   * @param userId User ID of participant
   * @param data Rejection request data (optional reason)
   * @returns Success response
   */
  rejectParticipant: async (eventId: string, userId: string, data?: { rejection_reason?: string }): Promise<{ status: string; message: string; rejected_count: number }> => {
    const response = await workoutClient.post(`/api/v1/events/${eventId}/participants/${userId}/reject`, data)
    return response.data
  },

  /**
   * Rank participants in a competitive event (HR only, event creator only)
   * @param eventId Event ID
   * @param data Rankings data
   * @returns Success response
   */
  rankParticipants: async (eventId: string, data: UpdateRankingsRequest): Promise<{ status: string; message: string; updated_count: number }> => {
    const response = await workoutClient.post(`/api/v1/events/${eventId}/rank-participants`, data)
    return response.data
  },

  /**
   * Get event leaderboard (top 10 ranked participants)
   * @param eventId Event ID
   * @returns List of leaderboard entries
   */
  getEventLeaderboard: async (eventId: string): Promise<EventLeaderboardEntry[]> => {
    const response = await workoutClient.get<EventLeaderboardEntry[]>(`/api/v1/events/${eventId}/leaderboard`)
    return response.data
  },
}
