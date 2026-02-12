import { useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAppSelector } from '@/store/hooks'
import { workoutApi } from '@/services/api/workouts'
import { eventApi } from '@/services/api/events'
import { Button, Input, Select, Card, Alert, useToast } from '@/components/common'
import type { CreateWorkoutRequest, WorkoutCategory } from '@/types/workout'
import type { Event } from '@/types/event'

// Zod validation schema for creating workout
const workoutSchema = z.object({
  type: z.string().min(1, 'Workout type is required'),
  target_distance: z.number().min(0, 'Distance cannot be negative').optional(),
  target_duration: z.number().min(1, 'Duration must be at least 1 minute').optional(),
  target_calories: z.number().min(0, 'Calories cannot be negative').optional(),
  target_date: z.string().optional(),
  notes: z.string().max(500, 'Notes too long').optional(),
  eventId: z.string().optional(),
})

type WorkoutFormData = z.infer<typeof workoutSchema>

const workoutTypes = [
  { value: 'running', label: 'Running' },
  { value: 'cycling', label: 'Cycling' },
  { value: 'swimming', label: 'Swimming' },
  { value: 'weightlifting', label: 'Weightlifting' },
  { value: 'walking', label: 'Walking' },
  { value: 'yoga', label: 'Yoga' },
  { value: 'other', label: 'Other' },
]

const WorkoutForm = () => {
  const { user, isAuthenticated } = useAppSelector((state) => state.auth)
  const { showToast } = useToast() // Only for error messages
  const [category, setCategory] = useState<WorkoutCategory>('personal')
  const [selectedEventId, setSelectedEventId] = useState<string | undefined>()
  const [events, setEvents] = useState<Event[]>([])
  const [joinedEventIds, setJoinedEventIds] = useState<Set<string>>(new Set())
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  
  const isHRAdmin = user?.role === 'hr_admin' || user?.role === 'super_admin'

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
  } = useForm<WorkoutFormData>({
    resolver: zodResolver(workoutSchema),
    defaultValues: {
      type: '',
      target_distance: undefined,
      target_duration: undefined,
      target_calories: undefined,
      target_date: undefined,
      notes: undefined,
      eventId: undefined,
    },
  })

  // Fetch active events and check which ones user has joined (only for employees)
  useEffect(() => {
    if (isHRAdmin) {
      // HR admins don't need to see challenges in workout form
      setEvents([])
      return
    }
    
    const loadEvents = async () => {
      try {
        // Fetch all events, then filter for active ones (challenges)
        const allEvents = await eventApi.getEvents(undefined, 100)
        console.log('All events fetched:', allEvents)
        // Filter for active events (these are company challenges)
        const activeEvents = allEvents.filter(e => e.status === 'active')
        console.log('Active challenges:', activeEvents)
        setEvents(activeEvents)
        
        // Check which events user has joined
        if (user?.user_id) {
          const joinedIds = new Set<string>()
          for (const event of activeEvents) {
            try {
              const checkResult = await eventApi.checkUserJoined(event.event_id)
              if (checkResult.joined) {
                joinedIds.add(event.event_id)
              }
            } catch (err) {
              // Ignore errors, assume not joined
              console.error(`Failed to check join status for event ${event.event_id}:`, err)
            }
          }
          setJoinedEventIds(joinedIds)
        }
      } catch (error) {
        console.error('Failed to load events:', error)
      }
    }
    loadEvents()
  }, [user?.user_id, isHRAdmin])

  // Reset event selection when category changes
  useEffect(() => {
    if (category === 'personal') {
      setSelectedEventId(undefined)
    }
  }, [category])

  const onSubmit = async (data: WorkoutFormData) => {
    if (!isAuthenticated || !user) {
      setError('You must be logged in to create a workout.')
      return
    }

    // Validate that at least one target is set
    if (!data.target_distance && !data.target_duration && !data.target_calories) {
      setError('Please set at least one target (distance, duration, or calories).')
      return
    }

    // Validate challenge category - must be joined and selected
    if (category === 'challenge') {
      if (!selectedEventId) {
        setError('Please select a challenge for challenge workouts.')
        return
      }
      if (!joinedEventIds.has(selectedEventId)) {
        setError('Please join the challenge first before creating a workout.')
        return
      }
    }

    setError(null)
    setLoading(true)

    try {

      const workoutData: CreateWorkoutRequest = {
        type: data.type,
        target_distance: data.target_distance || undefined,
        target_duration: data.target_duration || undefined,
        target_calories: data.target_calories || undefined,
        target_date: data.target_date || undefined,
        notes: data.notes || undefined,
        category: category,
        eventId: category === 'challenge' ? selectedEventId : undefined,
      }

      // Step 1: Create workout (this publishes event to Redis and triggers notification)
      await workoutApi.createWorkout(workoutData)
      
      // Step 2: WebSocket/ToastContainer will automatically show toast when notification arrives
      // No need to poll or show toast manually - notification service handles it via WebSocket

      // Reset form
      reset()
      setCategory('personal')
      setSelectedEventId(undefined)
      
      // Trigger a refresh of workout lists by dispatching a custom event
      window.dispatchEvent(new CustomEvent('workoutCreated'))
    } catch (err: any) {
      const errorMessage = err.response?.data?.detail || 'Failed to create workout'
      setError(errorMessage)
      showToast(errorMessage, 'error')
    } finally {
      setLoading(false)
    }
  }

  // Show message if not authenticated
  if (!isAuthenticated || !user) {
    return (
      <Card title="Create Personal Workout" subtitle="Plan your fitness activities">
        <Alert variant="error">
          You must be logged in to create a workout. Please log in first.
        </Alert>
      </Card>
    )
  }

  const activeEvents = events.filter(e => e.status === 'active')

  return (
    <Card title={isHRAdmin ? "Create Personal Workout" : "Create Workout"} subtitle={`Creating workout plan for ${user.name || user.email}`}>
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Category Selection - Only show for employees, HR admin only sees personal */}
        {!isHRAdmin && (
          <div>
            <label className="block text-sm font-medium text-textSecondary mb-3">
              Workout Type
            </label>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <button
                type="button"
                onClick={() => setCategory('personal')}
                className={`
                  p-6 rounded-lg border-2 transition-all text-left
                  ${category === 'personal' 
                    ? 'border-primary bg-primary/10 shadow-neon' 
                    : 'border-border hover:border-primary/50 bg-surface'
                  }
                `}
              >
                <div className="flex items-start space-x-4">
                  <div className="text-3xl">🏃</div>
                  <div className="flex-1">
                    <div className="font-semibold text-textPrimary text-lg mb-1">Personal Fitness</div>
                    <div className="text-sm text-textSecondary">
                      Track your personal progress and goals.
                    </div>
                  </div>
                  {category === 'personal' && (
                    <div className="text-primary text-xl">✓</div>
                  )}
                </div>
              </button>
              
              <button
                type="button"
                onClick={() => setCategory('challenge')}
                className={`
                  p-6 rounded-lg border-2 transition-all text-left
                  ${category === 'challenge' 
                    ? 'border-primary bg-primary/10 shadow-neon' 
                    : 'border-border hover:border-primary/50 bg-surface'
                  }
                `}
              >
                <div className="flex items-start space-x-4">
                  <div className="text-3xl">🎯</div>
                  <div className="flex-1">
                    <div className="font-semibold text-textPrimary text-lg mb-1">Company Challenge</div>
                    <div className="text-sm text-textSecondary">
                      Join a company fitness challenge.
                    </div>
                  </div>
                  {category === 'challenge' && (
                    <div className="text-primary text-xl">✓</div>
                  )}
                </div>
              </button>
            </div>
          </div>
        )}

        {/* Challenge Selection - Employees select and join challenges */}
        {category === 'challenge' && !isHRAdmin && (
          <div>
            <label className="block text-sm font-medium text-textSecondary mb-2">
              Select Challenge
            </label>
            <div className="space-y-2">
              {activeEvents.length === 0 ? (
                <p className="text-sm text-textSecondary">
                  No active challenges available. Check back later!
                </p>
              ) : (
                activeEvents.map((event) => {
                  const isJoined = joinedEventIds.has(event.event_id)
                  return (
                    <div
                      key={event.event_id}
                      className={`flex items-center justify-between p-3 border rounded-lg ${
                        selectedEventId === event.event_id
                          ? 'border-primary bg-primary/5'
                          : 'border-border bg-surface'
                      }`}
                    >
                      <div className="flex-1">
                        <div className="font-medium text-textPrimary">{event.name}</div>
                        {event.description && (
                          <div className="text-sm text-textSecondary mt-1 line-clamp-1">
                            {event.description}
                          </div>
                        )}
                      </div>
                      <div className="flex items-center gap-2 ml-4">
                        {isJoined ? (
                          <span className="text-xs text-success px-2 py-1 bg-success/20 rounded">
                            Joined
                          </span>
                        ) : (
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={async (e) => {
                              e.preventDefault()
                              if (!user?.user_id) return
                              
                              try {
                                await eventApi.joinEvent(event.event_id, {
                                  user_id: user.user_id
                                })
                                // Mark as joined
                                setJoinedEventIds(prev => new Set(prev).add(event.event_id))
                                setSelectedEventId(event.event_id)
                                // Notification will come via WebSocket
                              } catch (err: any) {
                                const errorMsg = err.response?.data?.detail || 'Failed to join challenge'
                                showToast(errorMsg, 'error')
                                // If already joined, mark it
                                if (errorMsg.includes('already a participant')) {
                                  setJoinedEventIds(prev => new Set(prev).add(event.event_id))
                                }
                              }
                            }}
                          >
                            Join
                          </Button>
                        )}
                        <input
                          type="radio"
                          name="challenge"
                          checked={selectedEventId === event.event_id}
                          onChange={() => {
                            if (isJoined) {
                              setSelectedEventId(event.event_id)
                            }
                          }}
                          className="ml-2"
                          disabled={!isJoined}
                        />
                      </div>
                    </div>
                  )
                })
              )}
            </div>
            {!selectedEventId && activeEvents.length > 0 && (
              <p className="text-sm text-danger mt-2">Please select a challenge</p>
            )}
          </div>
        )}

        {/* Workout Type Select */}
        <Select
          label="Workout Type"
          placeholder="Select workout type"
          options={workoutTypes}
          {...register('type')}
          error={errors.type?.message}
          required
        />

        {/* Target Fields - At least one required */}
        <div className="space-y-4">
          <p className="text-sm font-medium text-textSecondary">
            Set your workout goals (at least one required):
          </p>

          {/* Target Distance */}
          <Input
            label="Target Distance (km)"
            type="number"
            step="0.1"
            placeholder="e.g., 5.0"
            {...register('target_distance', { valueAsNumber: true })}
            error={errors.target_distance?.message}
            helperText="Distance you plan to cover"
          />

          {/* Target Duration */}
          <Input
            label="Target Duration (minutes)"
            type="number"
            placeholder="e.g., 30"
            {...register('target_duration', { valueAsNumber: true })}
            error={errors.target_duration?.message}
            helperText="How long you plan to work out"
          />

          {/* Target Calories */}
          <Input
            label="Target Calories"
            type="number"
            step="0.1"
            placeholder="e.g., 300"
            {...register('target_calories', { valueAsNumber: true })}
            error={errors.target_calories?.message}
            helperText="Calories you plan to burn"
          />
        </div>

        {/* Target Date */}
        <Input
          label="Planned Date & Time"
          type="datetime-local"
          {...register('target_date')}
          error={errors.target_date?.message}
          helperText="When do you plan to do this workout?"
        />

        {/* Notes */}
        <div>
          <label className="block text-sm font-medium text-textSecondary mb-1">
            Notes (Optional)
          </label>
          <textarea
            {...register('notes')}
            rows={3}
            className="w-full px-3 py-2 border border-border rounded-lg bg-surface focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent"
            placeholder="Add any notes or description about your workout plan..."
          />
          {errors.notes && (
            <p className="mt-1 text-sm text-danger">{errors.notes.message}</p>
          )}
        </div>

        {/* Error Alert */}
        {error && (
          <Alert variant="error" onClose={() => setError(null)}>
            {error}
          </Alert>
        )}

        {/* Submit Button */}
        <Button
          type="submit"
          variant="primary"
          size="lg"
          fullWidth
          isLoading={loading}
          disabled={loading}
        >
          {loading ? 'Creating...' : 'Create Workout'}
        </Button>
      </form>
    </Card>
  )
}

export default WorkoutForm
