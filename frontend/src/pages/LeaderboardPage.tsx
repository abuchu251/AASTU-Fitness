import { useState } from 'react'
import LeaderboardTable from '@/features/leaderboard/LeaderboardTable'
import LeaderboardCard from '@/features/leaderboard/LeaderboardCard'
import { Button } from '@/components/common'

const LeaderboardPage = () => {
  const [viewMode, setViewMode] = useState<'table' | 'card'>('table')
  const [limit, setLimit] = useState(10)

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-secondary rounded-lg p-6 text-white relative overflow-hidden">
        <div className="relative z-10">
          <h1 className="text-3xl font-bold mb-2">Leaderboard</h1>
          <p className="text-textSecondary">See where you rank among your colleagues. Climb to the top!</p>
        </div>
        <div className="absolute bottom-0 left-0 right-0 h-1 bg-primary"></div>
      </div>

      {/* View Controls */}
      <div className="flex items-center justify-between bg-surface rounded-lg p-4 shadow-card">
        <div className="flex items-center space-x-3">
          <Button
            variant={viewMode === 'table' ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setViewMode('table')}
            className="rounded-md"
          >
            📊 Table View
          </Button>
          <Button
            variant={viewMode === 'card' ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setViewMode('card')}
            className="rounded-md"
          >
            🎴 Card View
          </Button>
        </div>
        
        <div className="flex items-center space-x-3">
          <span className="text-sm font-semibold text-textSecondary">Show:</span>
          <select
            value={limit}
            onChange={(e) => setLimit(Number(e.target.value))}
            className="px-4 py-2 bg-surface border border-border rounded-md focus:outline-none focus:ring-2 focus:ring-primary focus:border-primary text-textPrimary font-medium"
          >
            <option value={10}>Top 10</option>
            <option value={25}>Top 25</option>
            <option value={50}>Top 50</option>
            <option value={100}>Top 100</option>
          </select>
        </div>
      </div>

      {/* Leaderboard Display */}
      {viewMode === 'table' ? (
        <LeaderboardTable limit={limit} />
      ) : (
        <div className="max-w-2xl mx-auto">
          <LeaderboardCard limit={limit} />
        </div>
      )}
    </div>
  )
}

export default LeaderboardPage


