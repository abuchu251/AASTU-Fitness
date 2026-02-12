import { createSlice, PayloadAction } from '@reduxjs/toolkit'

interface WebSocketState {
  connected: boolean
  connecting: boolean
  error: string | null
  lastMessage: any | null
}

const initialState: WebSocketState = {
  connected: false,
  connecting: false,
  error: null,
  lastMessage: null,
}

const websocketSlice = createSlice({
  name: 'websocket',
  initialState,
  reducers: {
    setConnected: (state, action: PayloadAction<boolean>) => {
      state.connected = action.payload
      state.connecting = false
      if (action.payload) {
        state.error = null
      }
    },
    setConnecting: (state, action: PayloadAction<boolean>) => {
      state.connecting = action.payload
    },
    setError: (state, action: PayloadAction<string | null>) => {
      state.error = action.payload
      state.connecting = false
    },
    setLastMessage: (state, action: PayloadAction<any>) => {
      state.lastMessage = action.payload
    },
  },
})

export const { setConnected, setConnecting, setError, setLastMessage } = websocketSlice.actions
export default websocketSlice.reducer

