import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import { useAppDispatch, useAppSelector } from '@/store/hooks'
import { logout } from '@/store/slices/authSlice'
import { Button } from '@/components/common'

const Header = () => {
  const dispatch = useAppDispatch()
  const websocketState = useAppSelector((state) => state.websocket)
  const connected = websocketState.connected
  const { user, isAuthenticated } = useAppSelector((state) => state.auth)
  
  // Debug: Force re-render check
  useEffect(() => {
    if (import.meta.env.DEV) {
      console.log('[Header] WebSocket state updated:', websocketState)
    }
  }, [websocketState])

  return (
    <header className="bg-surface shadow-soft sticky top-0 z-30 h-header">
      <div className="flex items-center justify-between px-6 py-4 h-full">
        {/* Left side - Logo/Brand */}
        <Link to="/" className="flex items-center space-x-2">
          <video 
            src="/aastu-logo.mp4" 
            autoPlay 
            loop 
            muted 
            playsInline
            className="w-10 h-10 rounded-lg object-cover"
          />
          <span className="text-xl font-bold text-textPrimary hidden sm:inline">
            AASTU Fitness
          </span>
        </Link>

        {/* Right side - User info and actions */}
        <div className="flex items-center space-x-4 ml-auto">
          {/* WebSocket Status Indicator (only show when authenticated) */}
          {isAuthenticated && (
            <div className="flex items-center space-x-2">
              <div
                className={`w-2 h-2 rounded-full ${
                  connected ? 'bg-graphGreen' : 'bg-textSecondary'
                }`}
                title={connected ? 'WebSocket Connected' : 'WebSocket Disconnected'}
              />
              <span className="text-xs text-textSecondary hidden md:inline">
                {connected ? 'Live' : 'Offline'}
              </span>
            </div>
          )}

          {/* User Info & Logout */}
          {isAuthenticated && user ? (
            <>
              <div className="text-sm text-textPrimary hidden md:block">
                <span className="font-semibold">{user.name || user.email}</span>
                <span className="text-textSecondary ml-2 capitalize">
                  ({user.role?.replace('_', ' ')})
                </span>
              </div>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => dispatch(logout())}
              >
                Logout
              </Button>
            </>
          ) : (
            <Link to="/login">
              <Button variant="primary" size="sm">
                Login
              </Button>
            </Link>
          )}
        </div>
      </div>
    </header>
  )
}

export default Header

