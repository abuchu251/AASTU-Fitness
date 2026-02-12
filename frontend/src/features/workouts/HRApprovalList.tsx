import { useEffect, useState } from 'react'
import { useAppSelector } from '@/store/hooks'
import { workoutApi } from '@/services/api/workouts'
import { Card, Spinner, Badge, Button, Alert, Input } from '@/components/common'
import type { WorkoutRecord } from '@/types/workout'

const HRApprovalList = () => {
  const [workouts, setWorkouts] = useState<WorkoutRecord[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [approving, setApproving] = useState<string | null>(null)
  const [rejecting, setRejecting] = useState<string | null>(null)
  const { user } = useAppSelector((state) => state.auth)
  const [rejectionReason, setRejectionReason] = useState<Record<string, string>>({})
  const [showRejectForm, setShowRejectForm] = useState<Record<string, boolean>>({})
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null)
  
  const hrAdminId = user?.user_id || ''

  const loadPendingWorkouts = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await workoutApi.getPendingWorkouts(50)
      setWorkouts(data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load pending workouts')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadPendingWorkouts()
  }, [])

  const handleApprove = async (workoutId: string) => {
    if (!hrAdminId) {
      setMessage({ type: 'error', text: 'User ID not available' })
      return
    }

    try {
      setApproving(workoutId)
      setError(null)
      setMessage(null)
      
      await workoutApi.approveWorkout(workoutId, hrAdminId)
      
      setMessage({ type: 'success', text: `Workout ${workoutId} approved successfully!` })
      
      // Reload pending workouts
      await loadPendingWorkouts()
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to approve workout')
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to approve workout' })
    } finally {
      setApproving(null)
    }
  }

  const handleReject = async (workoutId: string) => {
    if (!hrAdminId) {
      setMessage({ type: 'error', text: 'User ID not available' })
      return
    }

    const reason = rejectionReason[workoutId]?.trim()
    if (!reason) {
      setMessage({ type: 'error', text: 'Please provide a rejection reason' })
      return
    }

    try {
      setRejecting(workoutId)
      setError(null)
      setMessage(null)
      
      await workoutApi.rejectWorkout(workoutId, hrAdminId, reason)
      
      setMessage({ type: 'success', text: `Workout ${workoutId} rejected.` })
      
      // Clear rejection form
      setRejectionReason({ ...rejectionReason, [workoutId]: '' })
      setShowRejectForm({ ...showRejectForm, [workoutId]: false })
      
      // Reload pending workouts
      await loadPendingWorkouts()
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to reject workout')
      setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to reject workout' })
    } finally {
      setRejecting(null)
    }
  }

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

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString()
  }

  if (loading) {
    return (
      <div className="flex justify-center py-8">
        <Spinner />
      </div>
    )
  }

  if (!user || (user.role !== 'hr_admin' && user.role !== 'super_admin')) {
    return (
      <Card>
        <Alert variant="error">
          Access denied. HR admin privileges required.
        </Alert>
      </Card>
    )
  }

  return (
    <Card title="Pending Workouts for Approval" subtitle="Review and approve/reject employee workout submissions">
      {/* Messages */}
      {message && (
        <Alert 
          variant={message.type === 'success' ? 'success' : 'error'}
          onClose={() => setMessage(null)}
          className="mb-4"
        >
          {message.text}
        </Alert>
      )}

      {error && (
        <Alert variant="error" onClose={() => setError(null)} className="mb-4">
          {error}
        </Alert>
      )}

      {/* Refresh Button */}
      <div className="mb-4">
        <Button variant="outline" size="sm" onClick={loadPendingWorkouts}>
          Refresh
        </Button>
      </div>

      {workouts.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          <p>No pending workouts</p>
          <p className="text-sm mt-2">All workouts have been reviewed</p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  User ID
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Type
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Duration
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Distance
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Calories
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Submitted
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {workouts.map((workout: WorkoutRecord) => (
                <tr key={workout.workout_id} className="hover:bg-gray-50">
                  <td className="px-4 py-3 whitespace-nowrap text-sm font-medium text-gray-900">
                    {workout.user_id}
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap">
                    <Badge className={getWorkoutTypeBadge(workout.type)}>
                      {workout.type}
                    </Badge>
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500">
                    {workout.duration} min
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500">
                    {workout.distance && workout.distance > 0 ? `${workout.distance} km` : '-'}
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500">
                    {workout.calories} cal
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500">
                    {formatDate(workout.created_at)}
                  </td>
                  <td className="px-4 py-3 whitespace-nowrap text-sm">
                    <div className="flex items-center space-x-2">
                      {!showRejectForm[workout.workout_id] ? (
                        <>
                          <Button
                            variant="primary"
                            size="sm"
                            onClick={() => handleApprove(workout.workout_id)}
                            isLoading={approving === workout.workout_id}
                            disabled={approving === workout.workout_id || rejecting === workout.workout_id}
                          >
                            Approve
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => setShowRejectForm({ ...showRejectForm, [workout.workout_id]: true })}
                            disabled={approving === workout.workout_id || rejecting === workout.workout_id}
                          >
                            Reject
                          </Button>
                        </>
                      ) : (
                        <div className="flex flex-col space-y-2 min-w-[300px]">
                          <Input
                            placeholder="Enter rejection reason..."
                            value={rejectionReason[workout.workout_id] || ''}
                            onChange={(e: React.ChangeEvent<HTMLInputElement>) => setRejectionReason({ ...rejectionReason, [workout.workout_id]: e.target.value })}
                            className="text-sm"
                          />
                          <div className="flex space-x-2">
                            <Button
                              variant="primary"
                              size="sm"
                              onClick={() => handleReject(workout.workout_id)}
                              isLoading={rejecting === workout.workout_id}
                              disabled={approving === workout.workout_id || rejecting === workout.workout_id}
                            >
                              Confirm Reject
                            </Button>
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => {
                                setShowRejectForm({ ...showRejectForm, [workout.workout_id]: false })
                                setRejectionReason({ ...rejectionReason, [workout.workout_id]: '' })
                              }}
                              disabled={approving === workout.workout_id || rejecting === workout.workout_id}
                            >
                              Cancel
                            </Button>
                          </div>
                        </div>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="mt-4 text-sm text-gray-500">
        Showing {workouts.length} pending workout{workouts.length !== 1 ? 's' : ''}
      </div>
    </Card>
  )
}

export default HRApprovalList
