import { useState } from 'react'
import { useAppSelector } from '@/store/hooks'
import WorkoutForm from '@/features/workouts/WorkoutForm'
import WorkoutsList from '@/features/workouts/WorkoutsList'
import HRApprovalList from '@/features/workouts/HRApprovalList'
import { Button } from '@/components/common'

type ViewMode = 'create' | 'finish' | 'history' | 'approve'

const WorkoutsPage = () => {
  const { user } = useAppSelector((state) => state.auth)
  const [viewMode, setViewMode] = useState<ViewMode>('create')
  
  const isHRAdmin = user?.role === 'hr_admin' || user?.role === 'super_admin'

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-secondary rounded-lg p-6 text-white relative overflow-hidden">
        <div className="relative z-10">
          <h1 className="text-3xl font-bold mb-2">Workouts</h1>
          <p className="text-textSecondary">Create workout plans, track your progress, and complete your fitness goals.</p>
        </div>
        <div className="absolute bottom-0 left-0 right-0 h-1 bg-primary"></div>
      </div>

      {/* Tab Navigation */}
      <div className="flex items-center space-x-3 border-b border-border pb-4">
        <Button
          variant={viewMode === 'create' ? 'primary' : 'ghost'}
          onClick={() => setViewMode('create')}
          className="rounded-md"
        >
          ➕ Create Personal Workout
        </Button>
        <Button
          variant={viewMode === 'finish' ? 'primary' : 'ghost'}
          onClick={() => setViewMode('finish')}
          className="rounded-md"
        >
          🏁 Finish Workout
        </Button>
        <Button
          variant={viewMode === 'history' ? 'primary' : 'ghost'}
          onClick={() => setViewMode('history')}
          className="rounded-md"
        >
          📊 View History
        </Button>
        {isHRAdmin && (
          <Button
            variant={viewMode === 'approve' ? 'primary' : 'ghost'}
            onClick={() => setViewMode('approve')}
            className="rounded-md"
          >
            ✅ HR Approval
          </Button>
        )}
      </div>

      {viewMode === 'create' && (
        <div className="max-w-2xl mx-auto">
          <WorkoutForm />
        </div>
      )}

      {viewMode === 'finish' && (
        <WorkoutsList showFilter={false} statusFilter={undefined} showFinishActions={true} showPlannedAndInProgress={true} />
      )}

      {viewMode === 'history' && (
        <WorkoutsList showFilter={false} statusFilter={undefined} showAllStatuses={true} />
      )}

      {viewMode === 'approve' && (
        <HRApprovalList />
      )}
    </div>
  )
}

export default WorkoutsPage

