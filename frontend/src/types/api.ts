/**
 * Common API types and interfaces
 */

export interface ApiError {
  detail: string
  status_code?: number
}

export interface ApiResponse<T> {
  data: T
  status: number
  message?: string
}

