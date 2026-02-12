import { useEffect } from 'react'
import AchievementsGrid from '@/features/achievements/AchievementsGrid'
import { useAppSelector, useAppDispatch } from '@/store/hooks'
import { fetchAchievements } from '@/store/slices/achievementsSlice'

const AchievementsPage = () => {
  const dispatch = useAppDispatch()
  const { user } = useAppSelector((state) => state.auth)
  const { achievements, loading } = useAppSelector((state) => state.achievements)
  const userId = user?.user_id || ''

  useEffect(() => {
    if (userId) {
      dispatch(fetchAchievements(userId))
    }
  }, [dispatch, userId])

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-secondary rounded-lg p-6 text-white relative overflow-hidden">
        <div className="relative z-10">
          <h1 className="text-3xl font-bold mb-2">Achievements</h1>
          <p className="text-textSecondary">Unlock badges, earn points, and showcase your fitness milestones.</p>
        </div>
        <div className="absolute bottom-0 left-0 right-0 h-1 bg-primary"></div>
      </div>

      <div className="max-w-4xl mx-auto">
        <AchievementsGrid achievements={achievements} loading={loading} />
      </div>
    </div>
  )
}

export default AchievementsPage


