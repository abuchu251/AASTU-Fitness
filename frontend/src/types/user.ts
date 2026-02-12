/**
 * User types for authentication and user management
 */

export interface User {
  user_id: string
  email: string
  name?: string
  role: 'employee' | 'hr_admin' | 'super_admin'
  is_active: boolean
  created_at?: string
}

export interface UserResponse {
  user_id: string
  email: string
  name?: string
  role: 'employee' | 'hr_admin' | 'super_admin'
  is_active: boolean
  created_at?: string
}

