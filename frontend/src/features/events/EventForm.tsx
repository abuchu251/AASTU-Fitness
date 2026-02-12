import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { eventApi } from '@/services/api/events'
import { Button, Input, Select, Card, Alert } from '@/components/common'
import type { EventCreateRequest, EventType, EventCategory } from '@/types/event'

// Zod validation schema
const eventSchema = z.object({
  name: z.string().min(1, 'Event name is required').max(255, 'Name too long'),
  description: z.string().max(1000, 'Description too long').optional(),
  start_date: z.string().min(1, 'Start date is required'),
  end_date: z.string().min(1, 'End date is required'),
  type: z.enum(['individual', 'team', 'both']).default('individual'),
}).refine((data) => {
  if (data.start_date && data.end_date) {
    return new Date(data.start_date) < new Date(data.end_date)
  }
  return true
}, {
  message: 'End date must be after start date',
  path: ['end_date']
})

type EventFormData = z.infer<typeof eventSchema>

interface EventFormProps {
  eventCategory?: EventCategory  // 'event' or 'challenge'
  onSuccess?: (event: any) => void
  onCancel?: () => void
}

const EventForm = ({ eventCategory = 'challenge', onSuccess, onCancel }: EventFormProps) => {
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
  } = useForm<EventFormData>({
    resolver: zodResolver(eventSchema),
    defaultValues: {
      name: '',
      description: '',
      type: 'individual',
    },
  })

  const onSubmit = async (data: EventFormData) => {
    try {
      setLoading(true)
      setError(null)

      const eventData: EventCreateRequest = {
        name: data.name,
        description: data.description || undefined,
        start_date: data.start_date || undefined,
        end_date: data.end_date || undefined,
        type: data.type as EventType,
        event_category: eventCategory,  // Pass the event category
      }

      const event = await eventApi.createEvent(eventData)
      
      reset()
      if (onSuccess) {
        onSuccess(event)
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create event')
    } finally {
      setLoading(false)
    }
  }

  const title = eventCategory === 'event' 
    ? 'Create Competitive Event' 
    : 'Create Company Challenge'
  const subtitle = eventCategory === 'event'
    ? 'Create a competitive fitness event where employees compete for rankings'
    : 'Create a fitness challenge for employees to join and submit workouts'

  return (
    <Card title={title} subtitle={subtitle}>
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        {/* Event Name */}
        <Input
          label="Event Name"
          type="text"
          placeholder={eventCategory === 'event' ? "e.g., Summer Fitness Competition 2025" : "e.g., Summer Fitness Challenge 2025"}
          {...register('name')}
          error={errors.name?.message}
          required
        />

        {/* Description */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Description
          </label>
          <textarea
            {...register('description')}
            rows={3}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="Describe the event, rules, and goals..."
          />
          {errors.description && (
            <p className="mt-1 text-sm text-red-600">{errors.description.message}</p>
          )}
        </div>

        {/* Event Type */}
        <Select
          label="Event Type"
          {...register('type')}
          error={errors.type?.message}
          options={[
            { value: 'individual', label: 'Individual' },
            { value: 'team', label: 'Team' },
            { value: 'both', label: 'Both Individual & Team' },
          ]}
          required
        />

        {/* Start Date */}
        <Input
          label="Start Date"
          type="datetime-local"
          {...register('start_date')}
          error={errors.start_date?.message}
          helperText="When does the event start?"
          required
        />

        {/* End Date */}
        <Input
          label="End Date"
          type="datetime-local"
          {...register('end_date')}
          error={errors.end_date?.message}
          helperText="When does the event end?"
          required
        />

        {/* Error Alert */}
        {error && (
          <Alert variant="error" onClose={() => setError(null)}>
            {error}
          </Alert>
        )}

        {/* Buttons */}
        <div className="flex space-x-3">
          <Button
            type="submit"
            variant="primary"
            size="lg"
            isLoading={loading}
            disabled={loading}
            className="flex-1"
          >
            {loading ? 'Creating...' : eventCategory === 'event' ? 'Create Event' : 'Create Challenge'}
          </Button>
          {onCancel && (
            <Button
              type="button"
              variant="outline"
              size="lg"
              onClick={onCancel}
              disabled={loading}
            >
              Cancel
            </Button>
          )}
        </div>
      </form>
    </Card>
  )
}

export default EventForm
