import { useState } from 'react'
import { useAppSelector } from '@/store/hooks'
import EventList from '@/features/events/EventList'
import EventForm from '@/features/events/EventForm'
import { Button } from '@/components/common'

type ViewMode = 'list' | 'createEvent' | 'createChallenge'

const EventsPage = () => {
  const { user } = useAppSelector((state) => state.auth)
  const [viewMode, setViewMode] = useState<ViewMode>('list')
  
  const isHRAdmin = user?.role === 'hr_admin' || user?.role === 'super_admin'

  const handleEventCreated = () => {
    // Refresh the event list
    window.dispatchEvent(new CustomEvent('eventCreated'))
    setViewMode('list')
  }

  // If showing form, render it
  if (viewMode === 'createEvent') {
    return (
      <div className="space-y-6">
        <div className="bg-secondary rounded-lg p-6 text-white relative overflow-hidden">
          <div className="relative z-10 flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold mb-2">Create Competitive Event</h1>
              <p className="text-textSecondary">Create a competitive fitness event where employees compete for rankings (1st-10th place).</p>
            </div>
          </div>
          <div className="absolute bottom-0 left-0 right-0 h-1 bg-primary"></div>
        </div>

        <div className="max-w-2xl mx-auto">
          <div className="mb-4">
            <Button
              variant="ghost"
              onClick={() => setViewMode('list')}
              className="mb-4"
            >
              ← Back to List
            </Button>
          </div>
          <EventForm
            eventCategory="event"
            onSuccess={handleEventCreated}
            onCancel={() => setViewMode('list')}
          />
        </div>
      </div>
    )
  }

  if (viewMode === 'createChallenge') {
    return (
      <div className="space-y-6">
        <div className="bg-secondary rounded-lg p-6 text-white relative overflow-hidden">
          <div className="relative z-10 flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold mb-2">Create Company Challenge</h1>
              <p className="text-textSecondary">Create a new fitness challenge for employees to join and submit workouts for HR approval.</p>
            </div>
          </div>
          <div className="absolute bottom-0 left-0 right-0 h-1 bg-primary"></div>
        </div>

        <div className="max-w-2xl mx-auto">
          <div className="mb-4">
            <Button
              variant="ghost"
              onClick={() => setViewMode('list')}
              className="mb-4"
            >
              ← Back to List
            </Button>
          </div>
          <EventForm
            eventCategory="challenge"
            onSuccess={handleEventCreated}
            onCancel={() => setViewMode('list')}
          />
        </div>
      </div>
    )
  }

  // Default list view
  return (
    <div className="space-y-6">
      {/* Header with Create Event button (HR Admin only) */}
      <div className="bg-secondary rounded-lg p-6 text-white relative overflow-hidden">
        <div className="relative z-10 flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold mb-2">Events & Challenges</h1>
            <p className="text-textSecondary">Join corporate fitness challenges, compete with your team, and earn rewards.</p>
          </div>
          {isHRAdmin && (
            <Button
              variant="primary"
              onClick={() => setViewMode('createEvent')}
            >
              + Create Event
            </Button>
          )}
        </div>
        <div className="absolute bottom-0 left-0 right-0 h-1 bg-primary"></div>
      </div>

      {/* Events Section */}
      <div className="mb-8">
        <div className="mb-4">
          <h2 className="text-2xl font-bold text-textPrimary flex items-center gap-2">
            <span className="text-blue-500">🏆</span>
            Competitive Events
          </h2>
          <p className="text-sm text-textSecondary mt-1">
            Employees compete for rankings. HR admins manually rank participants (1st-10th place).
          </p>
        </div>
        <EventList showFilter={true} eventCategory="event" />
      </div>
      
      {/* Challenges Section (HR Admin only) */}
      {isHRAdmin && (
        <div>
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-2xl font-bold text-textPrimary flex items-center gap-2">
                <span className="text-purple-500">🎯</span>
                Company Challenges
              </h2>
              <p className="text-sm text-textSecondary mt-1">
                Employees submit workouts for HR approval. Approved workouts earn achievement points.
              </p>
            </div>
            <Button
              variant="primary"
              onClick={() => setViewMode('createChallenge')}
            >
              + Create Challenge
            </Button>
          </div>
          <EventList showFilter={true} eventCategory="challenge" statusFilter="active" />
        </div>
      )}
    </div>
  )
}

export default EventsPage
