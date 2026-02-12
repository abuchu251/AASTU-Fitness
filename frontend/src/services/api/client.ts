import axios, { AxiosInstance, AxiosError, InternalAxiosRequestConfig } from 'axios'

// Get API URLs from environment variables
// In Kubernetes, these service ports are typically not exposed to the browser.
// Default to the API gateway, which is reachable from the user's machine.
const DEFAULT_GATEWAY_URL = 'http://localhost'
const WORKOUT_API_URL = import.meta.env.VITE_WORKOUT_API_URL || DEFAULT_GATEWAY_URL
const ACHIEVEMENT_API_URL = import.meta.env.VITE_ACHIEVEMENT_API_URL || DEFAULT_GATEWAY_URL
const LEADERBOARD_API_URL = import.meta.env.VITE_LEADERBOARD_API_URL || DEFAULT_GATEWAY_URL
const NOTIFICATION_API_URL = import.meta.env.VITE_NOTIFICATION_API_URL || DEFAULT_GATEWAY_URL
const AUTH_API_URL = import.meta.env.VITE_AUTH_API_URL || DEFAULT_GATEWAY_URL

// Request timeout configuration (30 seconds default)
const REQUEST_TIMEOUT = parseInt(import.meta.env.VITE_REQUEST_TIMEOUT || '30000', 10)

// Helper function to get auth token from localStorage
const getAuthToken = (): string | null => {
  if (typeof window !== 'undefined') {
    return localStorage.getItem('auth_token')
  }
  return null
}

// Request interceptor to add auth token to requests
const addAuthInterceptor = (client: AxiosInstance) => {
  client.interceptors.request.use(
    (config: InternalAxiosRequestConfig) => {
      const token = getAuthToken()
      if (token) {
        config.headers.Authorization = `Bearer ${token}`
      }
      return config
    },
    (error: AxiosError) => {
      return Promise.reject(error)
    }
  )
}

// Response interceptor to handle 401 (unauthorized) - logout user
const addAuthErrorInterceptor = (client: AxiosInstance) => {
  client.interceptors.response.use(
    (response) => response,
    (error: AxiosError) => {
      if (error.response?.status === 401) {
        // Token expired or invalid - clear auth
        localStorage.removeItem('auth_token')
        // Redirect to login if not already there
        if (typeof window !== 'undefined' && !window.location.pathname.includes('/login')) {
          window.location.href = '/login'
        }
      }
      return Promise.reject(error)
    }
  )
}

// Create axios instances for each service
export const workoutClient: AxiosInstance = axios.create({
  baseURL: WORKOUT_API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: REQUEST_TIMEOUT, // Configurable timeout (default: 30 seconds)
})

// Add auth interceptors
addAuthInterceptor(workoutClient)
addAuthErrorInterceptor(workoutClient)

export const achievementClient: AxiosInstance = axios.create({
  baseURL: ACHIEVEMENT_API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
})
addAuthInterceptor(achievementClient)
addAuthErrorInterceptor(achievementClient)

export const leaderboardClient: AxiosInstance = axios.create({
  baseURL: LEADERBOARD_API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
})
addAuthInterceptor(leaderboardClient)
addAuthErrorInterceptor(leaderboardClient)

export const notificationClient: AxiosInstance = axios.create({
  baseURL: NOTIFICATION_API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
})
addAuthInterceptor(notificationClient)
addAuthErrorInterceptor(notificationClient)

export const authClient: AxiosInstance = axios.create({
  baseURL: AUTH_API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
})

// Request interceptor for logging (development only)
if (import.meta.env.DEV) {
  const addRequestInterceptor = (client: AxiosInstance, serviceName: string) => {
    client.interceptors.request.use(
      (config: InternalAxiosRequestConfig) => {
        console.log(`[${serviceName}] Request:`, config.method?.toUpperCase(), config.url)
        return config
      },
      (error: AxiosError) => {
        console.error(`[${serviceName}] Request Error:`, error)
        return Promise.reject(error)
      }
    )
  }

  addRequestInterceptor(workoutClient, 'Workout')
  addRequestInterceptor(achievementClient, 'Achievement')
  addRequestInterceptor(leaderboardClient, 'Leaderboard')
  addRequestInterceptor(notificationClient, 'Notification')
  addRequestInterceptor(authClient, 'Auth')
}

// Response interceptor for error handling
const addResponseInterceptor = (client: AxiosInstance, serviceName: string) => {
  client.interceptors.response.use(
    (response) => response,
    (error: AxiosError) => {
      if (error.response) {
        // Server responded with error status
        console.error(`[${serviceName}] Response Error:`, error.response.status, error.response.data)
      } else if (error.request) {
        // Request made but no response received
        console.error(`[${serviceName}] Network Error:`, error.request)
      } else {
        // Something else happened
        console.error(`[${serviceName}] Error:`, error.message)
      }
      return Promise.reject(error)
    }
  )
}

addResponseInterceptor(workoutClient, 'Workout')
addResponseInterceptor(achievementClient, 'Achievement')
addResponseInterceptor(leaderboardClient, 'Leaderboard')
addResponseInterceptor(notificationClient, 'Notification')
addResponseInterceptor(authClient, 'Auth')

// Export API base URLs for WebSocket connections
export const API_URLS = {
  workout: WORKOUT_API_URL,
  achievement: ACHIEVEMENT_API_URL,
  leaderboard: LEADERBOARD_API_URL,
  notification: NOTIFICATION_API_URL,
  auth: AUTH_API_URL,
}




