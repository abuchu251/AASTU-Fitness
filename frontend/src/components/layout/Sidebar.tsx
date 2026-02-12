import { Link, useLocation } from 'react-router-dom'
import { useAppSelector } from '@/store/hooks'

interface NavItem {
  label: string
  path: string
  icon?: string
  badge?: number
  adminOnly?: boolean
}

const Sidebar = () => {
  const location = useLocation()
  const { user } = useAppSelector((state) => state.auth)
  const { unreadCount } = useAppSelector((state) => state.notifications)
  const isHRAdmin = user?.role === 'hr_admin' || user?.role === 'super_admin'

  const navItems: NavItem[] = [
    { label: 'Dashboard', path: '/dashboard', icon: '📊' },
    { label: 'Workouts', path: '/workouts', icon: '🏋️' },
    { label: 'Events', path: '/events', icon: '🎯' },
    { label: 'Leaderboard', path: '/leaderboard', icon: '🏆' },
    { label: 'Achievements', path: '/achievements', icon: '⭐' },
    { 
      label: 'Notifications', 
      path: '/notifications', 
      icon: '🔔',
      badge: unreadCount > 0 ? unreadCount : undefined,
    },
  ]

  return (
    <aside className="fixed left-0 top-0 h-screen w-sidebar bg-secondary text-white flex flex-col z-40">
      {/* Logo/Brand */}
      <div className="p-6 border-b border-secondary-light">
        <Link to="/" className="flex items-center space-x-3">
          <video 
            src="/aastu-logo.mp4" 
            autoPlay 
            loop 
            muted 
            playsInline
            className="w-10 h-10 rounded-lg object-cover"
          />
          <div>
            <h1 className="text-lg font-bold text-white">AASTU</h1>
            <p className="text-xs text-textSecondary">Fitness</p>
          </div>
        </Link>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-2 overflow-y-auto">
        {navItems.map((item) => {
          // Skip admin-only items for non-admin users
          if (item.adminOnly && !isHRAdmin) return null

          const isActive = location.pathname === item.path || 
            (item.path !== '/' && location.pathname.startsWith(item.path))

          return (
            <Link
              key={item.path}
              to={item.path}
              className={`
                flex items-center justify-between px-4 py-3 rounded-lg transition-all duration-200
                ${isActive 
                  ? 'bg-primary text-secondary font-semibold' 
                  : 'text-gray-300 hover:bg-secondary-light hover:text-white'
                }
              `}
            >
              <div className="flex items-center space-x-3">
                {item.icon && <span className="text-xl">{item.icon}</span>}
                <span>{item.label}</span>
              </div>
              {item.badge && item.badge > 0 && (
                <span className="bg-danger text-white text-xs font-bold rounded-full w-5 h-5 flex items-center justify-center">
                  {item.badge > 99 ? '99+' : item.badge}
                </span>
              )}
            </Link>
          )
        })}
      </nav>

      {/* User Info Footer */}
      {user && (
        <div className="p-4 border-t border-secondary-light">
          <Link to="/profile" className="flex items-center space-x-3 hover:bg-secondary-light rounded-lg p-2 -m-2 transition-colors">
            <div className="w-10 h-10 bg-primary rounded-full flex items-center justify-center">
              <span className="text-secondary font-bold text-sm">
                {user.name?.charAt(0).toUpperCase() || user.email?.charAt(0).toUpperCase() || 'U'}
              </span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-white truncate">
                {user.name || user.email}
              </p>
              <p className="text-xs text-textSecondary capitalize">
                {user.role?.replace('_', ' ')}
              </p>
            </div>
          </Link>
        </div>
      )}
    </aside>
  )
}

export default Sidebar
