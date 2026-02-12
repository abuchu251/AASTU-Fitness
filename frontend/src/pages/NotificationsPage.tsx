import NotificationCenter from '@/features/notifications/NotificationCenter'
import { useAppSelector } from '@/store/hooks'

const NotificationsPage = () => {
  const { user } = useAppSelector((state) => state.auth)
  const userId = user?.user_id || ''

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-secondary rounded-lg p-6 text-white relative overflow-hidden">
        <div className="relative z-10">
          <h1 className="text-3xl font-bold mb-2">Notifications</h1>
          <p className="text-textSecondary">Stay updated with your achievements, workout approvals, and challenge updates.</p>
        </div>
        <div className="absolute bottom-0 left-0 right-0 h-1 bg-primary"></div>
      </div>

      <div className="max-w-4xl mx-auto">
        <NotificationCenter userId={userId} showFilter={true} />
      </div>
    </div>
  )
}

export default NotificationsPage


