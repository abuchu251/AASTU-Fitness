import { Card, Badge, Spinner } from '@/components/common'
import type { Achievement } from '@/types/achievement'

interface AchievementsGridProps {
  achievements?: Achievement[]
  loading?: boolean
  userId?: string
  showFilter?: boolean
}

const AchievementsGrid = ({ achievements = [], loading = false }: AchievementsGridProps) => {
  if (loading) {
    return (
      <div className="flex justify-center py-12">
        <Spinner />
      </div>
    )
  }

  if (achievements.length === 0) {
    return (
      <div className="text-center py-12">
        <p className="text-textSecondary text-lg">No achievements yet. Start working out to earn achievements!</p>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      {achievements.map((achievement) => (
        <Card key={achievement.achievement_id} className="p-6">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h3 className="text-lg font-semibold text-textPrimary mb-1">
                {achievement.type}
              </h3>
              {achievement.level && (
                <Badge variant="success">Level {achievement.level}</Badge>
              )}
            </div>
            <div className="text-2xl">⭐</div>
          </div>
          
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm text-textSecondary">Points:</span>
              <span className="text-sm font-semibold text-textPrimary">{achievement.points}</span>
            </div>
            {achievement.reason && (
              <p className="text-sm text-textSecondary mt-2">{achievement.reason}</p>
            )}
            {achievement.created_at && (
              <p className="text-xs text-textSecondary mt-2">
                {new Date(achievement.created_at).toLocaleDateString()}
              </p>
            )}
          </div>
        </Card>
      ))}
    </div>
  )
}

export default AchievementsGrid

