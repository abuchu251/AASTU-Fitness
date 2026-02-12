import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { eventApi } from '@/services/api/events'
import { leaderboardApi } from '@/services/api'
import { Card, Spinner, Badge, Button, Alert } from '@/components/common'
import type { Event, LeaderboardEntry } from '@/types'
import { useAppSelector } from '@/store/hooks'

const EventDetailPage = () => {
  const { eventId } = useParams<{ eventId: string }>()
  const navigate = useNavigate()
  const { user } = useAppSelector((state) => state.auth)
  const userId = user?.user_id || ''
  const [event, setEvent] = useState<Event | null>(null)
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [loadingLeaderboard, setLoadingLeaderboard] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [joinLoading, setJoinLoading] = useState(false)
  const [joinError, setJoinError] = useState<string | null>(null)
  const [joinSuccess, setJoinSuccess] = useState(false)

  useEffect(() => {
    if (eventId) {
      loadEvent()
    }
  }, [eventId])

  const loadEvent = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await eventApi.getEvent(eventId!)
      setEvent(data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load event')
    } finally {
      setLoading(false)
    }
  }

  const loadLeaderboard = async () => {
    try {
      setLoadingLeaderboard(true)
      // For competitive events, use event-specific leaderboard
      if (event?.event_category === 'event') {
        const data = await eventApi.getEventLeaderboard(eventId!)
        // Convert EventLeaderboardEntry to LeaderboardEntry format
        setLeaderboard(data.map((entry, index) => ({
          user_id: entry.user_id,
          rank: entry.position || index + 1,
          total_points: entry.points || 0
        })))
      } else {
        // For challenges, use general leaderboard
        const data = await leaderboardApi.getTopUsers(20, eventId)
        setLeaderboard(data)
      }
    } catch (err: any) {
      console.error('Failed to load leaderboard:', err)
    } finally {
      setLoadingLeaderboard(false)
    }
  }

  useEffect(() => {
    if (event) {
      loadLeaderboard()
    }
  }, [event])

  const handleJoin = async () => {
    if (!userId) {
      setJoinError('Please enter a User ID first')
      return
    }

    try {
      setJoinLoading(true)
      setJoinError(null)
      await eventApi.joinEvent(eventId!, { user_id: userId })
      setJoinSuccess(true)
      await loadEvent() // Refresh event to update participant count
    } catch (err: any) {
      setJoinError(err.response?.data?.detail || 'Failed to join event')
    } finally {
      setJoinLoading(false)
    }
  }

  const handleLeave = async () => {
    if (!userId) {
      setJoinError('Please enter a User ID first')
      return
    }

    try {
      setJoinLoading(true)
      setJoinError(null)
      await eventApi.leaveEvent(eventId!, userId)
      setJoinSuccess(false)
      await loadEvent() // Refresh event
    } catch (err: any) {
      setJoinError(err.response?.data?.detail || 'Failed to leave event')
    } finally {
      setJoinLoading(false)
    }
  }

  const getStatusBadge = (status: string) => {
    const statusColors: Record<string, string> = {
      draft: 'bg-surfaceAlt text-textSecondary',
      active: 'bg-success/20 text-success',
      completed: 'bg-graphBlue/20 text-graphBlue',
      cancelled: 'bg-danger/20 text-danger',
    }
    const statusLabels: Record<string, string> = {
      draft: 'Draft',
      active: 'Active',
      completed: 'Completed',
      cancelled: 'Cancelled',
    }
    return (
      <Badge className={statusColors[status] || 'bg-surfaceAlt text-textSecondary'}>
        {statusLabels[status] || status}
      </Badge>
    )
  }

  const formatDate = (dateString?: string) => {
    if (!dateString) return 'Not set'
    return new Date(dateString).toLocaleString()
  }

  if (loading) {
    return (
      <div className="flex justify-center py-8">
        <Spinner />
      </div>
    )
  }

  if (error || !event) {
    return (
      <Card>
        <Alert variant="error">
          {error || 'Event not found'}
        </Alert>
        <div className="mt-4">
          <Button variant="outline" onClick={() => navigate('/events')}>
            Back to Events
          </Button>
        </div>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-secondary rounded-lg p-6 text-white relative overflow-hidden">
        <div className="relative z-10">
          <Button 
            variant="ghost" 
            onClick={() => navigate('/events')}
            className="mb-4 text-white hover:bg-secondary-light"
          >
            ← Back to Events
          </Button>
          <h1 className="text-3xl font-bold mb-2">{event.name}</h1>
          <p className="text-textSecondary">{event.description || 'No description provided'}</p>
        </div>
        <div className="absolute bottom-0 left-0 right-0 h-1 bg-primary"></div>
      </div>

      {/* Event Details */}
      <Card title="Event Information">
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            {getStatusBadge(event.status)}
            <Badge className="bg-primary/20 text-secondary">
              {event.type}
            </Badge>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <h3 className="font-semibold text-textPrimary mb-1">Start Date</h3>
              <p className="text-textSecondary">{formatDate(event.start_date)}</p>
            </div>
            <div>
              <h3 className="font-semibold text-textPrimary mb-1">End Date</h3>
              <p className="text-textSecondary">{formatDate(event.end_date)}</p>
            </div>
          </div>

          {event.participant_count !== undefined && (
            <div>
              <h3 className="font-semibold text-textPrimary mb-1">Participants</h3>
              <p className="text-textSecondary">{event.participant_count} participants</p>
            </div>
          )}

          {/* Join/Leave Button */}
          {event.status === 'active' && (
            <div className="pt-4 border-t">
              {joinError && (
                <Alert variant="error" onClose={() => setJoinError(null)} className="mb-4">
                  {joinError}
                </Alert>
              )}
              {joinSuccess && (
                <Alert variant="success" className="mb-4">
                  Successfully joined the event!
                </Alert>
              )}
              <Button
                variant="primary"
                onClick={joinSuccess ? handleLeave : handleJoin}
                isLoading={joinLoading}
                disabled={joinLoading || !userId}
              >
                {joinSuccess ? 'Leave Event' : 'Join Event'}
              </Button>
              {!userId && (
                <p className="text-sm text-textSecondary mt-2">
                  Please log in to join events
                </p>
              )}
            </div>
          )}
        </div>
      </Card>

      {/* Event Leaderboard */}
      <Card title="Event Leaderboard">
        {loadingLeaderboard ? (
          <div className="flex justify-center py-8">
            <Spinner />
          </div>
        ) : leaderboard.length === 0 ? (
          <div className="text-center py-8 text-textSecondary">
            <p>No leaderboard data yet</p>
            <p className="text-sm mt-2">Submit workouts for this event to appear on the leaderboard</p>
          </div>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-border">
            <table className="min-w-full divide-y divide-border">
              <thead className="bg-surfaceAlt">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-textSecondary uppercase">
                    Rank
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-textSecondary uppercase">
                    User ID
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-textSecondary uppercase">
                    Total Points
                  </th>
                </tr>
              </thead>
              <tbody className="bg-surface divide-y divide-border">
                {leaderboard.map((entry) => (
                  <tr key={entry.user_id} className="hover:bg-surfaceAlt transition-colors">
                    <td className="px-4 py-3 whitespace-nowrap text-sm font-semibold text-textPrimary">
                      #{entry.rank || '-'}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap text-sm text-textSecondary">
                      {entry.user_id}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap text-sm font-semibold text-textPrimary">
                      {entry.total_points} pts
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  )
}

export default EventDetailPage
