import { authClient } from './client'

export interface LoginRequest {
  email: string
  password: string
}

export interface RegisterRequest {
  email: string
  password: string
  name: string
  role: 'employee' | 'hr_admin'
  department?: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
}

export interface UserResponse {
  user_id: string
  email: string
  name?: string
  role: 'employee' | 'hr_admin' | 'super_admin'
  department?: string
  is_active: boolean
  created_at?: string
}

export interface UpdateProfileRequest {
  name?: string
  department?: string
}

export const authApi = {
  /**
   * Login user
   * @param credentials Login credentials
   * @returns JWT token response
   */
  login: async (credentials: LoginRequest): Promise<TokenResponse> => {
    const response = await authClient.post<TokenResponse>(
      '/api/v1/auth/login',
      { email: credentials.email, password: credentials.password }
    )
    return response.data
  },

  /**
   * Register new user
   * @param data Registration data
   * @returns Success response
   */
  register: async (data: RegisterRequest): Promise<{ message: string; user_id: string }> => {
    const response = await authClient.post<{ message: string; user_id: string }>(
      '/api/v1/auth/register',
      data
    )
    return response.data
  },

  /**
   * Get current user info
   * @param token JWT token
   * @returns User information
   */
  getCurrentUser: async (token: string): Promise<UserResponse> => {
    const response = await authClient.get<UserResponse>(
      '/api/v1/auth/me',
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    )
    return response.data
  },

  /**
   * Get user by ID (for admin purposes)
   * @param userId User ID
   * @param token JWT token
   * @returns User information
   */
  getUser: async (userId: string, token: string): Promise<UserResponse> => {
    const response = await authClient.get<UserResponse>(
      `/api/v1/auth/users/${userId}`,
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    )
    return response.data
  },

  /**
   * Update user profile
   * @param token JWT token
   * @param data Profile data to update
   * @returns Updated user information
   */
  updateProfile: async (token: string, data: UpdateProfileRequest): Promise<UserResponse> => {
    const response = await authClient.put<UserResponse>(
      '/api/v1/auth/me',
      data,
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    )
    return response.data
  },

  /**
   * Health check endpoint
   * @returns Service health status
   */
  healthCheck: async (): Promise<{ status: string; service: string }> => {
    const response = await authClient.get<{ status: string; service: string }>('/health')
    return response.data
  },
}

