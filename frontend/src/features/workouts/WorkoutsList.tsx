import { useEffect, useState } from 'react'
import { useAppDispatch, useAppSelector } from '@/store/hooks'
import { fetchWorkouts } from '@/store/slices/workoutsSlice'
import { workoutApi } from '@/services/api/workouts'
import { Card, Spinner, Badge, Button, useToast } from '@/components/common'
import type { WorkoutRecord, WorkoutStatus } from '@/types/workout'

interface WorkoutsListProps {
  statusFilter?: WorkoutStatus  // Filter by status: 'planned', 'in_progress', 'completed', 'pending', 'approved', 'rejected'
  showFilter?: boolean
  showFinishActions?: boolean  // Show update progress and finish buttons
  showPlannedAndInProgress?: boolean  // Show both planned and in_progress workouts
  showAllStatuses?: boolean  // Show all statuses including pending/approved/rejected (for history)
}

const WorkoutsList = ({ statusFilter, showFinishActions = false, showPlannedAndInProgress = false, showAllStatuses = false }: WorkoutsListProps) => {
  const dispatch = useAppDispatch()
  const { workouts, loading, error } = useAppSelector((state) => state.workouts)
  const { user } = useAppSelector((state) => state.auth)
  const { showToast } = useToast()
  const [updatingId, setUpdatingId] = useState<string | null>(null)
  const [progressData, setProgressData] = useState<Record<string, { distance?: number; calories?: number }>>({})
  const [allWorkouts, setAllWorkouts] = useState<WorkoutRecord[]>([])

  // Listen for workout creation events to refresh the list
  useEffect(() => {
    const handleWorkoutCreated = () => {
      if (showPlannedAndInProgress) {
        Promise.all([
          dispatch(fetchWorkouts({ userId: user?.user_id, status: 'planned', limit: 100 })),
          dispatch(fetchWorkouts({ userId: user?.user_id, status: 'in_progress', limit: 100 }))
        ]).then(([plannedResult, inProgressResult]) => {
          const planned = plannedResult.payload as WorkoutRecord[]
          const inProgress = inProgressResult.payload as WorkoutRecord[]
          const combined = [...planned, ...inProgress]
          const unique = combined.filter((w, index, self) => 
            index === self.findIndex((w2) => w2.workout_id === w.workout_id)
          )
          setAllWorkouts(unique)
        })
      } else {
        dispatch(fetchWorkouts({ userId: user?.user_id, status: statusFilter, limit: 100 }))
      }
    }
    
    window.addEventListener('workoutCreated', handleWorkoutCreated)
    return () => window.removeEventListener('workoutCreated', handleWorkoutCreated)
  }, [dispatch, user?.user_id, statusFilter, showPlannedAndInProgress])

  useEffect(() => {
    if (showPlannedAndInProgress) {
      // Fetch both planned and in_progress workouts
      Promise.all([
        dispatch(fetchWorkouts({ userId: user?.user_id, status: 'planned', limit: 100 })),
        dispatch(fetchWorkouts({ userId: user?.user_id, status: 'in_progress', limit: 100 }))
      ]).then(([plannedResult, inProgressResult]) => {
        const planned = plannedResult.payload as WorkoutRecord[]
        const inProgress = inProgressResult.payload as WorkoutRecord[]
        // Combine and deduplicate by workout_id
        const combined = [...planned, ...inProgress]
        const unique = combined.filter((w, index, self) => 
          index === self.findIndex((w2) => w2.workout_id === w.workout_id)
        )
        setAllWorkouts(unique)
      })
    } else if (showAllStatuses) {
      // Fetch all statuses for history view (completed, approved, rejected, pending)
      // We'll fetch all and filter on frontend
      Promise.all([
        dispatch(fetchWorkouts({ userId: user?.user_id, status: 'completed', limit: 100 })),
        dispatch(fetchWorkouts({ userId: user?.user_id, status: 'approved', limit: 100 })),
        dispatch(fetchWorkouts({ userId: user?.user_id, status: 'rejected', limit: 100 })),
        dispatch(fetchWorkouts({ userId: user?.user_id, status: 'pending', limit: 100 }))
      ]).then(([completedResult, approvedResult, rejectedResult, pendingResult]) => {
        const completed = completedResult.payload as WorkoutRecord[]
        const approved = approvedResult.payload as WorkoutRecord[]
        const rejected = rejectedResult.payload as WorkoutRecord[]
        const pending = pendingResult.payload as WorkoutRecord[]
        const combined = [...completed, ...approved, ...rejected, ...pending]
        const unique = combined.filter((w, index, self) => 
          index === self.findIndex((w2) => w2.workout_id === w.workout_id)
        )
        setAllWorkouts(unique)
      })
    } else {
      // Fetch workouts with status filter - only current user's workouts
      dispatch(fetchWorkouts({ userId: user?.user_id, status: statusFilter, limit: 100 }))
    }
  }, [dispatch, user?.user_id, statusFilter, showPlannedAndInProgress, showAllStatuses])

  // Use allWorkouts if showPlannedAndInProgress or showAllStatuses, otherwise use workouts from store
  const displayWorkouts = (showPlannedAndInProgress || showAllStatuses) ? allWorkouts : workouts

  const getWorkoutTypeBadge = (type: string) => {
    const colors: Record<string, string> = {
      running: 'bg-blue-100 text-blue-800',
      cycling: 'bg-green-100 text-green-800',
      swimming: 'bg-cyan-100 text-cyan-800',
      weightlifting: 'bg-purple-100 text-purple-800',
      yoga: 'bg-pink-100 text-pink-800',
      other: 'bg-gray-100 text-gray-800',
    }
    return colors[type.toLowerCase()] || colors.other
  }

  const getStatusBadge = (status?: string) => {
    const statusColors: Record<string, string> = {
      planned: 'bg-surfaceAlt text-textSecondary',
      in_progress: 'bg-primary/20 text-primary',
      completed: 'bg-success/20 text-success',
      pending: 'bg-warning/20 text-warning',
      approved: 'bg-success/20 text-success',
      rejected: 'bg-danger/20 text-danger',
    }
    const statusLabel: Record<string, string> = {
      planned: 'Planned',
      in_progress: 'In Progress',
      completed: 'Completed',
      pending: 'Pending',
      approved: 'Approved',
      rejected: 'Rejected',
    }
    if (!status) return null
    return (
      <Badge className={statusColors[status] || 'bg-gray-100 text-gray-800'}>
        {statusLabel[status] || status}
      </Badge>
    )
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString()
  }

  const handleUpdateProgress = async (workoutId: string) => {
    const progress = progressData[workoutId]
    if (!progress || (progress.distance === undefined && progress.calories === undefined)) {
      showToast('Please enter at least distance or calories', 'warning')
      return
    }

    setUpdatingId(workoutId)
    try {
      await workoutApi.updateProgress(workoutId, {
        current_distance: progress.distance,
        current_calories: progress.calories,
      })
      showToast('Progress updated successfully!', 'success')
      // Refresh workouts
      if (showPlannedAndInProgress) {
        Promise.all([
          dispatch(fetchWorkouts({ userId: user?.user_id, status: 'planned', limit: 100 })),
          dispatch(fetchWorkouts({ userId: user?.user_id, status: 'in_progress', limit: 100 }))
        ]).then(([plannedResult, inProgressResult]) => {
          const planned = plannedResult.payload as WorkoutRecord[]
          const inProgress = inProgressResult.payload as WorkoutRecord[]
          const combined = [...planned, ...inProgress]
          const unique = combined.filter((w, index, self) => 
            index === self.findIndex((w2) => w2.workout_id === w.workout_id)
          )
          setAllWorkouts(unique)
        })
      } else {
        dispatch(fetchWorkouts({ userId: user?.user_id, status: statusFilter, limit: 100 }))
      }
      // Clear progress data for this workout
      setProgressData((prev) => {
        const newData = { ...prev }
        delete newData[workoutId]
        return newData
      })
    } catch (err: any) {
      showToast(err.response?.data?.detail || 'Failed to update progress', 'error')
    } finally {
      setUpdatingId(null)
    }
  }

  const handleFinishWorkout = async (workoutId: string) => {
    setUpdatingId(workoutId)
    try {
      await workoutApi.finishWorkout(workoutId)
      showToast('Workout completed successfully! 🎉', 'success')
      // Refresh workouts
      if (showPlannedAndInProgress) {
        Promise.all([
          dispatch(fetchWorkouts({ userId: user?.user_id, status: 'planned', limit: 100 })),
          dispatch(fetchWorkouts({ userId: user?.user_id, status: 'in_progress', limit: 100 }))
        ]).then(([plannedResult, inProgressResult]) => {
          const planned = plannedResult.payload as WorkoutRecord[]
          const inProgress = inProgressResult.payload as WorkoutRecord[]
          const combined = [...planned, ...inProgress]
          const unique = combined.filter((w, index, self) => 
            index === self.findIndex((w2) => w2.workout_id === w.workout_id)
          )
          setAllWorkouts(unique)
        })
      } else {
        dispatch(fetchWorkouts({ userId: user?.user_id, status: statusFilter, limit: 100 }))
      }
    } catch (err: any) {
      showToast(err.response?.data?.detail || 'Failed to finish workout', 'error')
    } finally {
      setUpdatingId(null)
    }
  }

  if (loading) {
    return (
      <div className="flex justify-center py-8">
        <Spinner />
      </div>
    )
  }

  if (error) {
    return (
      <Card>
        <div className="text-center py-8 text-danger">
          <p>Error loading workouts: {error}</p>
        </div>
      </Card>
    )
  }

  const title = showAllStatuses
    ? 'Workout History'
    : statusFilter === 'completed' 
    ? 'Workout History' 
    : statusFilter === 'in_progress' 
    ? 'Finish Workout' 
    : 'My Workouts'

  return (
    <Card title={title}>
      {displayWorkouts.length === 0 ? (
        <div className="text-center py-8 text-textSecondary">
          <p className="text-lg mb-2">
            {showAllStatuses
              ? 'No workout history yet'
              : statusFilter === 'completed' 
              ? 'No completed workouts yet' 
              : statusFilter === 'in_progress'
              ? 'No workouts in progress'
              : 'No workouts found'}
          </p>
          <p className="text-sm">
            {showAllStatuses
              ? 'Complete or submit workouts to see them here'
              : statusFilter === 'in_progress' 
              ? 'Create a workout and start tracking to see it here'
              : 'Create your first workout to get started!'}
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {displayWorkouts.map((workout: WorkoutRecord) => (
            <div
              key={workout.workout_id}
              className="bg-surfaceAlt rounded-lg p-6 border border-border"
            >
              <div className="flex items-start justify-between mb-4">
                <div className="flex-1">
                  <div className="flex items-center space-x-3 mb-2">
                    <Badge className={getWorkoutTypeBadge(workout.type)}>
                      {workout.type}
                    </Badge>
                    {getStatusBadge(workout.status)}
                    {workout.category && (
                      <Badge variant={workout.category === 'personal' ? 'info' : 'default'}>
                        {workout.category === 'personal' ? 'Personal' : 'Challenge'}
                      </Badge>
                    )}
                  </div>
                  {workout.notes && (
                    <p className="text-sm text-textSecondary mt-2">{workout.notes}</p>
                  )}
                </div>
                <div className="text-sm text-textSecondary">
                  {formatDate(workout.created_at)}
                </div>
              </div>

              {/* Target Goals */}
              {(workout.target_distance || workout.target_duration || workout.target_calories) && (
                <div className="mb-4 p-3 bg-surface rounded border border-border">
                  <p className="text-xs font-semibold text-textSecondary mb-2">TARGET GOALS:</p>
                  <div className="grid grid-cols-3 gap-4 text-sm">
                    {workout.target_distance && (
                      <div>
                        <span className="text-textSecondary">Distance: </span>
                        <span className="font-semibold text-textPrimary">{workout.target_distance} km</span>
                      </div>
                    )}
                    {workout.target_duration && (
                      <div>
                        <span className="text-textSecondary">Duration: </span>
                        <span className="font-semibold text-textPrimary">{workout.target_duration} min</span>
                      </div>
                    )}
                    {workout.target_calories && (
                      <div>
                        <span className="text-textSecondary">Calories: </span>
                        <span className="font-semibold text-textPrimary">{workout.target_calories} cal</span>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Current Progress (for in_progress workouts) */}
              {workout.status === 'in_progress' && (
                <div className="mb-4 p-3 bg-primary/5 rounded border border-primary/20">
                  <p className="text-xs font-semibold text-textSecondary mb-2">CURRENT PROGRESS:</p>
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <span className="text-textSecondary">Distance: </span>
                      <span className="font-semibold text-textPrimary">
                        {workout.current_distance !== null && workout.current_distance !== undefined
                          ? `${workout.current_distance} km`
                          : '-'}
                      </span>
                    </div>
                    <div>
                      <span className="text-textSecondary">Calories: </span>
                      <span className="font-semibold text-textPrimary">
                        {workout.current_calories !== null && workout.current_calories !== undefined
                          ? `${workout.current_calories} cal`
                          : '-'}
                      </span>
                    </div>
                  </div>
                </div>
              )}

              {/* Final Results (for completed workouts) */}
              {workout.status === 'completed' && (
                <div className="mb-4 p-3 bg-success/5 rounded border border-success/20">
                  <p className="text-xs font-semibold text-textSecondary mb-2">FINAL RESULTS:</p>
                  <div className="grid grid-cols-3 gap-4 text-sm">
                    {workout.distance && (
                      <div>
                        <span className="text-textSecondary">Distance: </span>
                        <span className="font-semibold text-textPrimary">{workout.distance} km</span>
                      </div>
                    )}
                    {workout.duration && (
                      <div>
                        <span className="text-textSecondary">Duration: </span>
                        <span className="font-semibold text-textPrimary">{workout.duration} min</span>
                      </div>
                    )}
                    {workout.calories && (
                      <div>
                        <span className="text-textSecondary">Calories: </span>
                        <span className="font-semibold text-textPrimary">{workout.calories} cal</span>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Submit Button for Planned Workouts */}
              {showFinishActions && workout.status === 'planned' && (
                <div className="mt-4 p-4 bg-surface rounded border border-border">
                  <p className="text-sm font-semibold text-textPrimary mb-3">
                    Ready to submit this workout?
                  </p>
                  <p className="text-xs text-textSecondary mb-4">
                    Submit your workout to mark it as completed. You can track progress first, or submit directly.
                  </p>
                  <div className="grid grid-cols-2 gap-4 mb-4">
                    <div>
                      <label className="block text-xs font-medium text-textSecondary mb-1">
                        Distance Covered (km) - Optional
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        placeholder="0.0"
                        value={progressData[workout.workout_id]?.distance || ''}
                        onChange={(e) => {
                          const value = e.target.value ? parseFloat(e.target.value) : undefined
                          setProgressData((prev) => ({
                            ...prev,
                            [workout.workout_id]: {
                              ...prev[workout.workout_id],
                              distance: value,
                            },
                          }))
                        }}
                        className="w-full px-3 py-2 border border-border rounded-lg bg-surface focus:outline-none focus:ring-2 focus:ring-primary"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-textSecondary mb-1">
                        Calories Burned - Optional
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        placeholder="0"
                        value={progressData[workout.workout_id]?.calories || ''}
                        onChange={(e) => {
                          const value = e.target.value ? parseFloat(e.target.value) : undefined
                          setProgressData((prev) => ({
                            ...prev,
                            [workout.workout_id]: {
                              ...prev[workout.workout_id],
                              calories: value,
                            },
                          }))
                        }}
                        className="w-full px-3 py-2 border border-border rounded-lg bg-surface focus:outline-none focus:ring-2 focus:ring-primary"
                      />
                    </div>
                  </div>
                  <div className="flex space-x-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={async () => {
                        // Start tracking: update progress to make it in_progress
                        const progress = progressData[workout.workout_id]
                        setUpdatingId(workout.workout_id)
                        try {
                          await workoutApi.updateProgress(workout.workout_id, {
                            current_distance: progress?.distance,
                            current_calories: progress?.calories,
                          })
                          showToast('Workout tracking started!', 'success')
                          // Refresh workouts
                          if (showPlannedAndInProgress) {
                            Promise.all([
                              dispatch(fetchWorkouts({ userId: user?.user_id, status: 'planned', limit: 100 })),
                              dispatch(fetchWorkouts({ userId: user?.user_id, status: 'in_progress', limit: 100 }))
                            ]).then(([plannedResult, inProgressResult]) => {
                              const planned = plannedResult.payload as WorkoutRecord[]
                              const inProgress = inProgressResult.payload as WorkoutRecord[]
                              const combined = [...planned, ...inProgress]
                              const unique = combined.filter((w, index, self) => 
                                index === self.findIndex((w2) => w2.workout_id === w.workout_id)
                              )
                              setAllWorkouts(unique)
                            })
                          }
                        } catch (err: any) {
                          showToast(err.response?.data?.detail || 'Failed to start tracking', 'error')
                        } finally {
                          setUpdatingId(null)
                        }
                      }}
                      isLoading={updatingId === workout.workout_id}
                      disabled={updatingId === workout.workout_id}
                    >
                      Start Tracking
                    </Button>
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => handleFinishWorkout(workout.workout_id)}
                      isLoading={updatingId === workout.workout_id}
                      disabled={updatingId === workout.workout_id}
                      className={workout.category === 'challenge' ? 'bg-purple-600 hover:bg-purple-700 text-white' : ''}
                    >
                      {workout.category === 'challenge' ? 'Submit Challenge' : 'Submit Workout'}
                    </Button>
                  </div>
                </div>
              )}

              {/* Progress Update Form (for in_progress workouts) */}
              {showFinishActions && workout.status === 'in_progress' && (
                <div className="mt-4 p-4 bg-surface rounded border border-border">
                  <p className="text-sm font-semibold text-textPrimary mb-3">Update Progress:</p>
                  <div className="grid grid-cols-2 gap-4 mb-4">
                    <div>
                      <label className="block text-xs font-medium text-textSecondary mb-1">
                        Current Distance (km)
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        placeholder="0.0"
                        value={progressData[workout.workout_id]?.distance || workout.current_distance || ''}
                        onChange={(e) => {
                          const value = e.target.value ? parseFloat(e.target.value) : undefined
                          setProgressData((prev) => ({
                            ...prev,
                            [workout.workout_id]: {
                              ...prev[workout.workout_id],
                              distance: value,
                            },
                          }))
                        }}
                        className="w-full px-3 py-2 border border-border rounded-lg bg-surface focus:outline-none focus:ring-2 focus:ring-primary"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-textSecondary mb-1">
                        Current Calories
                      </label>
                      <input
                        type="number"
                        step="0.1"
                        placeholder="0"
                        value={progressData[workout.workout_id]?.calories || workout.current_calories || ''}
                        onChange={(e) => {
                          const value = e.target.value ? parseFloat(e.target.value) : undefined
                          setProgressData((prev) => ({
                            ...prev,
                            [workout.workout_id]: {
                              ...prev[workout.workout_id],
                              calories: value,
                            },
                          }))
                        }}
                        className="w-full px-3 py-2 border border-border rounded-lg bg-surface focus:outline-none focus:ring-2 focus:ring-primary"
                      />
                    </div>
                  </div>
                  <div className="flex space-x-2">
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => handleUpdateProgress(workout.workout_id)}
                      isLoading={updatingId === workout.workout_id}
                      disabled={updatingId === workout.workout_id}
                    >
                      Track Progress
                    </Button>
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => handleFinishWorkout(workout.workout_id)}
                      isLoading={updatingId === workout.workout_id}
                      disabled={updatingId === workout.workout_id}
                      className={workout.category === 'challenge' ? 'bg-purple-600 hover:bg-purple-700 text-white' : ''}
                    >
                      {workout.category === 'challenge' ? 'Submit Challenge' : 'Submit Workout'}
                    </Button>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </Card>
  )
}

export default WorkoutsList