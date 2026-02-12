import { useEffect } from 'react'
import { wsManager } from '@/services/websocket'
import { useAppSelector } from '@/store/hooks'

interface UseWebSocketOptions {
  autoConnect?: boolean
  onConnect?: () => void
  onError?: (error: Event) => void
  onMessage?: (data: any) => void
  onDisconnect?: () => void
}

export const useWebSocket = (options: UseWebSocketOptions = {}) => {
  const {
    autoConnect = true,
    onConnect,
  } = options

  const { connected } = useAppSelector((state) => state.websocket)

  useEffect(() => {
    if (!autoConnect) return

    // Connect WebSocket
    wsManager.connect()

    // Call onConnect when connected
    if (onConnect && connected) {
      onConnect()
    }

    // Note: WebSocketManager handles errors and messages internally via Redux
    // The onError and onMessage callbacks are not directly supported by the current implementation
    // but the WebSocket state is available via Redux store

    // Cleanup on unmount
    return () => {
      // Don't disconnect on unmount - keep connection alive for other components
      // wsManager.disconnect()
    }
  }, [autoConnect, connected, onConnect])

  return {
    connect: () => wsManager.connect(),
    disconnect: () => wsManager.disconnect(),
    isConnected: () => wsManager.isConnected(),
  }
}
