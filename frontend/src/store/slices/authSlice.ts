import { createSlice, createAsyncThunk, PayloadAction } from '@reduxjs/toolkit'
import { authApi, LoginRequest, RegisterRequest, UserResponse } from '@/services/api/auth'

interface AuthState {
  token: string | null
  user: UserResponse | null
  isAuthenticated: boolean
  loading: boolean
  error: string | null
}

const initialState: AuthState = {
  token: localStorage.getItem('auth_token'),
  user: null,
  isAuthenticated: false, // Don't assume authenticated just because token exists
  loading: false,
  error: null,
}

// Async thunks
const extractErrorMessage = (error: any): string => {
  const detail = error.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((e: any) => e.msg || e.message || JSON.stringify(e)).join(', ')
  }
  if (detail && typeof detail === 'object') {
    return detail.msg || detail.message || JSON.stringify(detail)
  }
  return error.message || 'An error occurred'
}

export const login = createAsyncThunk(
  'auth/login',
  async (credentials: LoginRequest, { rejectWithValue }) => {
    try {
      const response = await authApi.login(credentials)
      // Store token
      localStorage.setItem('auth_token', response.access_token)
      // Fetch user info
      const user = await authApi.getCurrentUser(response.access_token)
      return { token: response.access_token, user }
    } catch (error: any) {
      return rejectWithValue(extractErrorMessage(error))
    }
  }
)

export const register = createAsyncThunk(
  'auth/register',
  async (data: RegisterRequest, { rejectWithValue }) => {
    try {
      await authApi.register(data)
      // Auto-login after registration
      const loginResponse = await authApi.login({ email: data.email, password: data.password })
      localStorage.setItem('auth_token', loginResponse.access_token)
      const userInfo = await authApi.getCurrentUser(loginResponse.access_token)
      return { token: loginResponse.access_token, user: userInfo }
    } catch (error: any) {
      return rejectWithValue(extractErrorMessage(error))
    }
  }
)

export const loadUser = createAsyncThunk(
  'auth/loadUser',
  async (_, { rejectWithValue, getState }) => {
    try {
      const state = getState() as { auth: AuthState }
      const token = state.auth.token || localStorage.getItem('auth_token')
      if (!token) {
        throw new Error('No token available')
      }
      const user = await authApi.getCurrentUser(token)
      return user
    } catch (error: any) {
      return rejectWithValue(extractErrorMessage(error))
    }
  }
)

export const logout = createAsyncThunk('auth/logout', async () => {
  localStorage.removeItem('auth_token')
  return null
})

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    clearError: (state) => {
      state.error = null
    },
    setUser: (state, action: PayloadAction<UserResponse>) => {
      state.user = action.payload
    },
  },
  extraReducers: (builder) => {
    builder
      // Login
      .addCase(login.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(login.fulfilled, (state, action: PayloadAction<{ token: string; user: UserResponse }>) => {
        state.loading = false
        state.token = action.payload.token
        state.user = action.payload.user
        state.isAuthenticated = true
        state.error = null
      })
      .addCase(login.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string
        state.isAuthenticated = false
      })
      // Register
      .addCase(register.pending, (state) => {
        state.loading = true
        state.error = null
      })
      .addCase(register.fulfilled, (state, action: PayloadAction<{ token: string; user: UserResponse }>) => {
        state.loading = false
        state.token = action.payload.token
        state.user = action.payload.user
        state.isAuthenticated = true
        state.error = null
      })
      .addCase(register.rejected, (state, action) => {
        state.loading = false
        state.error = action.payload as string
        state.isAuthenticated = false
      })
      // Load User
      .addCase(loadUser.pending, (state) => {
        state.loading = true
      })
      .addCase(loadUser.fulfilled, (state, action: PayloadAction<UserResponse>) => {
        state.loading = false
        state.user = action.payload
        state.isAuthenticated = true
      })
      .addCase(loadUser.rejected, (state) => {
        state.loading = false
        state.token = null
        state.user = null
        state.isAuthenticated = false
        localStorage.removeItem('auth_token')
      })
      // Logout
      .addCase(logout.fulfilled, (state) => {
        state.token = null
        state.user = null
        state.isAuthenticated = false
        state.error = null
      })
  },
})

export const { clearError, setUser } = authSlice.actions
export default authSlice.reducer
