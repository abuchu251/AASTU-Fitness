import { useEffect, useState } from 'react'
import { useAppSelector } from '@/store/hooks'
import { eventApi } from '@/services/api/events'
import { API_URLS } from '@/services/api/client'
import { Card, Spinner, Badge, Button, Alert, Select, Input, useToast } from '@/components/common'
import type { Event } from '@/types/event'
import { useNavigate } from 'react-router-dom'
import EventRankingSection from './EventRankingSection'

interface EventListProps {
  statusFilter?: string
  eventCategory?: string  // Filter by 'event' or 'challenge'
  showFilter?: boolean
}

const EventList = ({ statusFilter, eventCategory, showFilter = true }: EventListProps) => {
  const navigate = useNavigate()
  const { user } = useAppSelector((state) => state.auth)
  const { showToast } = useToast()
  const [events, setEvents] = useState<Event[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [filterStatus, setFilterStatus] = useState<string>(statusFilter || 'all')
  
  // If statusFilter prop is provided, use it and disable filter UI
  const effectiveStatusFilter = statusFilter || filterStatus
  const [expandedEvents, setExpandedEvents] = useState<Set<string>>(new Set())
  const [participants, setParticipants] = useState<Record<string, any[]>>({})
  const [loadingParticipants, setLoadingParticipants] = useState<Record<string, boolean>>({})
  const [userNames, setUserNames] = useState<Record<string, string>>({})
  const [rejectingUserId, setRejectingUserId] = useState<string | null>(null)
  const [rejectionReasons, setRejectionReasons] = useState<Record<string, string>>({})
  const [joinedEventIds, setJoinedEventIds] = useState<Set<string>>(new Set())
  const [joiningEventId, setJoiningEventId] = useState<string | null>(null)
  
  const isHRAdmin = user?.role === 'hr_admin' || user?.role === 'super_admin'

  const loadEvents = async () => {
    try {
      setLoading(true)
      setError(null)
      const status = effectiveStatusFilter === 'all' ? undefined : effectiveStatusFilter
      const data = await eventApi.getEvents(status, 50, eventCategory)
      setEvents(data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load events')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadEvents()
    // Listen for custom event to refresh list after event creation
    window.addEventListener('eventCreated', loadEvents)
    return () => {
      window.removeEventListener('eventCreated', loadEvents)
    }
  }, [effectiveStatusFilter, eventCategory])

  // Listen for event creation to refresh list
  useEffect(() => {
    const handleEventCreated = () => {
      loadEvents()
    }
    window.addEventListener('eventCreated', handleEventCreated)
    return () => {
      window.removeEventListener('eventCreated', handleEventCreated)
    }
  }, [filterStatus, eventCategory])

  // Check which events user has joined (for employees viewing events)
  useEffect(() => {
    if (!user?.user_id || isHRAdmin || eventCategory !== 'event') return
    
    const checkJoinedEvents = async () => {
      const joinedIds = new Set<string>()
      for (const event of events) {
        if (event.event_category === 'event') {
          try {
            const result = await eventApi.checkUserJoined(event.event_id)
            if (result.joined) {
              joinedIds.add(event.event_id)
            }
          } catch (err) {
            // Ignore errors
          }
        }
      }
      setJoinedEventIds(joinedIds)
    }
    
    if (events.length > 0) {
      checkJoinedEvents()
    }
  }, [events, user?.user_id, isHRAdmin, eventCategory])

  const loadParticipants = async (eventId: string) => {
    if (!isHRAdmin) return
    
    try {
      setLoadingParticipants(prev => ({ ...prev, [eventId]: true }))
      const participantsData = await eventApi.getEventParticipants(eventId)
      setParticipants(prev => ({ ...prev, [eventId]: participantsData }))
      
      // Fetch user names for participants using public endpoint
      const namePromises = participantsData.map(async (p: any) => {
        if (!userNames[p.user_id]) {
          try {
            const response = await fetch(
              `${API_URLS.auth}/api/v1/auth/users/${p.user_id}/public`
            )
            if (response.ok) {
              const userData = await response.json()
              setUserNames(prev => ({ ...prev, [p.user_id]: userData.name || userData.email || p.user_id }))
            } else {
              setUserNames(prev => ({ ...prev, [p.user_id]: p.user_id }))
            }
          } catch (err) {
            setUserNames(prev => ({ ...prev, [p.user_id]: p.user_id }))
          }
        }
      })
      await Promise.all(namePromises)
    } catch (err: any) {
      console.error('Failed to load participants:', err)
    } finally {
      setLoadingParticipants(prev => ({ ...prev, [eventId]: false }))
    }
  }

  const toggleEventDetails = (eventId: string) => {
    setExpandedEvents(prev => {
      const newSet = new Set(prev)
      if (newSet.has(eventId)) {
        newSet.delete(eventId)
      } else {
        newSet.add(eventId)
        if (!participants[eventId]) {
          loadParticipants(eventId)
        }
      }
      return newSet
    })
  }

  const handleApprove = async (eventId: string, userId: string) => {
    try {
      await eventApi.approveParticipant(eventId, userId)
      showToast('Challenge participation approved!', 'success')
      // Reload participants
      await loadParticipants(eventId)
      // Reload events to update counts
      await loadEvents()
    } catch (err: any) {
      showToast(err.response?.data?.detail || 'Failed to approve', 'error')
    }
  }

  const handleReject = async (eventId: string, userId: string) => {
    const reason = rejectionReasons[`${eventId}-${userId}`] || ''
    try {
      await eventApi.rejectParticipant(eventId, userId, { rejection_reason: reason })
      showToast('Challenge participation rejected', 'success')
      setRejectingUserId(null)
      setRejectionReasons(prev => {
        const newReasons = { ...prev }
        delete newReasons[`${eventId}-${userId}`]
        return newReasons
      })
      // Reload participants
      await loadParticipants(eventId)
      // Reload events to update counts
      await loadEvents()
    } catch (err: any) {
      showToast(err.response?.data?.detail || 'Failed to reject', 'error')
    }
  }

  const handleParticipate = async (eventId: string) => {
    if (!user?.user_id) {
      showToast('You must be logged in to participate', 'error')
      return
    }
    
    setJoiningEventId(eventId)
    try {
      await eventApi.joinEvent(eventId, { user_id: user.user_id })
      showToast('Successfully joined the event!', 'success')
      setJoinedEventIds(prev => new Set(prev).add(eventId))
      await loadEvents() // Refresh to update participant count
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || 'Failed to join event'
      showToast(errorMsg, 'error')
      // If already joined, mark it
      if (errorMsg.includes('already a participant')) {
        setJoinedEventIds(prev => new Set(prev).add(eventId))
      }
    } finally {
      setJoiningEventId(null)
    }
  }

  const handleLeaveEvent = async (eventId: string) => {
    if (!user?.user_id) return
    
    setJoiningEventId(eventId)
    try {
      await eventApi.leaveEvent(eventId, user.user_id)
      showToast('Successfully left the event', 'success')
      setJoinedEventIds(prev => {
        const newSet = new Set(prev)
        newSet.delete(eventId)
        return newSet
      })
      await loadEvents()
    } catch (err: any) {
      showToast(err.response?.data?.detail || 'Failed to leave event', 'error')
    } finally {
      setJoiningEventId(null)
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
      <Badge className={statusColors[status] || 'bg-gray-100 text-gray-800'}>
        {statusLabels[status] || status}
      </Badge>
    )
  }

  const getTypeBadge = (type: string) => {
    const typeColors: Record<string, string> = {
      individual: 'bg-purple-100 text-purple-800',
      team: 'bg-orange-100 text-orange-800',
      both: 'bg-indigo-100 text-indigo-800',
    }
    return (
      <Badge className={typeColors[type] || 'bg-gray-100 text-gray-800'}>
        {type}
      </Badge>
    )
  }

  const getCategoryBadge = (category?: string) => {
    if (category === 'event') {
      return (
        <Badge className="bg-blue-500 text-white font-semibold">
          🏆 Competition
        </Badge>
      )
    } else {
      return (
        <Badge className="bg-purple-500 text-white font-semibold">
          🎯 Challenge
        </Badge>
      )
    }
  }

  const formatDate = (dateString?: string) => {
    if (!dateString) return 'Not set'
    return new Date(dateString).toLocaleDateString()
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
        <Alert variant="error" onClose={() => setError(null)}>
          {error}
        </Alert>
      </Card>
    )
  }

  const getCardTitle = () => {
    if (eventCategory === 'event') {
      return '🏆 Competitive Events'
    } else if (eventCategory === 'challenge') {
      return '🎯 Company Challenges'
    }
    return 'Events & Challenges'
  }

  return (
    <Card title={getCardTitle()}>
      {showFilter && !statusFilter && (
        <div className="mb-4 flex items-center space-x-4">
          <Select
            label="Filter by Status"
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            options={[
              { value: 'all', label: 'All Events' },
              { value: 'draft', label: 'Draft' },
              { value: 'active', label: 'Active' },
              { value: 'completed', label: 'Completed' },
              { value: 'cancelled', label: 'Cancelled' },
            ]}
            className="w-48"
          />
          <Button variant="outline" size="sm" onClick={loadEvents}>
            Refresh
          </Button>
        </div>
      )}

      {events.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          <p>No events found</p>
          {filterStatus !== 'all' && (
            <p className="text-sm mt-2">Try changing the filter</p>
          )}
        </div>
      ) : (
        <div className="space-y-4">
          {events.map((event) => {
            const isExpanded = expandedEvents.has(event.event_id)
            const eventParticipants = participants[event.event_id] || []
            const isLoadingParticipants = loadingParticipants[event.event_id]
            
            return (
              <div 
                key={event.event_id} 
                className={`border rounded-lg overflow-hidden ${
                  event.event_category === 'event' 
                    ? 'border-l-4 border-l-blue-500 bg-blue-50/30' 
                    : 'border-l-4 border-l-purple-500 bg-purple-50/30'
                }`}
              >
                <div
                  className="p-4 hover:bg-surfaceAlt transition-colors cursor-pointer"
                  onClick={() => !isHRAdmin && navigate(`/events/${event.event_id}`)}
                >
                  <div className="flex items-start justify-between mb-2">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <h3 className="text-lg font-semibold text-gray-900">
                          {event.name}
                        </h3>
                        {getCategoryBadge(event.event_category)}
                      </div>
                      {event.event_category === 'event' && (
                        <p className="text-xs text-blue-600 font-medium">
                          🏆 Competitive Event - Rankings determine points (1st=10, 2nd=9, ..., 10th=1)
                        </p>
                      )}
                      {event.event_category === 'challenge' && (
                        <p className="text-xs text-purple-600 font-medium">
                          🎯 Company Challenge - Submit workouts for HR approval
                        </p>
                      )}
                    </div>
                    <div className="flex gap-2 ml-2">
                      {getStatusBadge(event.status)}
                      {getTypeBadge(event.type)}
                    </div>
                  </div>
                  
                  {event.description && (
                    <p className="text-sm text-gray-600 mb-3 line-clamp-2">
                      {event.description}
                    </p>
                  )}

                  <div className="space-y-1 text-sm text-gray-500">
                    <div>
                      <span className="font-medium">Start:</span> {formatDate(event.start_date)}
                    </div>
                    <div>
                      <span className="font-medium">End:</span> {formatDate(event.end_date)}
                    </div>
                    {event.participant_count !== undefined && (
                      <div>
                        <span className="font-medium">Participants:</span> {event.participant_count}
                      </div>
                    )}
                  </div>

                  {isHRAdmin && (
                    <div className="mt-4">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={(e) => {
                          e.stopPropagation()
                          toggleEventDetails(event.event_id)
                        }}
                      >
                        {isExpanded ? '▼ Hide Details' : '▶ View Details'}
                      </Button>
                    </div>
                  )}

                  {!isHRAdmin && (
                    <div className="mt-4">
                      {event.event_category === 'event' ? (
                        // For competitive events, show "Participate" or "Joined + Leave" button
                        joinedEventIds.has(event.event_id) ? (
                          <div className="flex gap-2">
                            <Button
                              variant="outline"
                              size="sm"
                              className="flex-1 border-success text-success"
                              onClick={(e) => {
                                e.stopPropagation()
                                navigate(`/events/${event.event_id}`)
                              }}
                            >
                              ✓ Joined
                            </Button>
                            <Button
                              variant="danger"
                              size="sm"
                              onClick={(e) => {
                                e.stopPropagation()
                                handleLeaveEvent(event.event_id)
                              }}
                              isLoading={joiningEventId === event.event_id}
                              disabled={joiningEventId === event.event_id}
                            >
                              Leave
                            </Button>
                          </div>
                        ) : (
                          <Button
                            variant="primary"
                            size="sm"
                            fullWidth
                            onClick={(e) => {
                              e.stopPropagation()
                              handleParticipate(event.event_id)
                            }}
                            isLoading={joiningEventId === event.event_id}
                            disabled={joiningEventId === event.event_id}
                          >
                            Participate
                          </Button>
                        )
                      ) : (
                        // For challenges, show "View Details"
                        <Button
                          variant="primary"
                          size="sm"
                          fullWidth
                          onClick={(e) => {
                            e.stopPropagation()
                            navigate(`/events/${event.event_id}`)
                          }}
                        >
                          View Details
                        </Button>
                      )}
                    </div>
                  )}
                </div>

                {/* Expandable Details for HR Admin */}
                {isHRAdmin && isExpanded && (
                  <div className="border-t bg-surfaceAlt p-4">
                    {event.event_category === 'challenge' ? (
                      <>
                        <h4 className="font-semibold text-textPrimary mb-4">Challenge Participants</h4>
                    {isLoadingParticipants ? (
                      <div className="flex justify-center py-4">
                        <Spinner />
                      </div>
                    ) : eventParticipants.length === 0 ? (
                      <p className="text-textSecondary">No participants yet</p>
                    ) : (
                      <div className="space-y-3">
                        {eventParticipants.map((participant: any) => {
                          const userName = userNames[participant.user_id] || participant.user_id
                          const hasPending = participant.has_pending_workouts
                          const pendingCount = participant.pending_workout_count || 0
                          const isRejecting = rejectingUserId === `${event.event_id}-${participant.user_id}`
                          
                          return (
                            <div
                              key={participant.participant_id}
                              className={`p-3 rounded-lg border ${
                                hasPending
                                  ? 'bg-warning/10 border-warning/30'
                                  : 'bg-surface border-border'
                              }`}
                            >
                              <div className="flex items-center justify-between">
                                <div className="flex-1">
                                  <div className="font-medium text-textPrimary">{userName}</div>
                                  <div className="text-sm text-textSecondary">
                                    Joined: {new Date(participant.joined_at).toLocaleDateString()}
                                  </div>
                                  {hasPending && (
                                    <div className="text-sm text-warning mt-1">
                                      {pendingCount} pending workout{pendingCount !== 1 ? 's' : ''}
                                    </div>
                                  )}
                                </div>
                                {hasPending && (
                                  <div className="flex items-center gap-2 ml-4">
                                    {isRejecting ? (
                                      <div className="flex items-center gap-2">
                                        <Input
                                          type="text"
                                          placeholder="Rejection reason (optional)"
                                          value={rejectionReasons[`${event.event_id}-${participant.user_id}`] || ''}
                                          onChange={(e) => setRejectionReasons(prev => ({
                                            ...prev,
                                            [`${event.event_id}-${participant.user_id}`]: e.target.value
                                          }))}
                                          className="w-48"
                                        />
                                        <Button
                                          variant="danger"
                                          size="sm"
                                          onClick={() => handleReject(event.event_id, participant.user_id)}
                                        >
                                          Confirm Reject
                                        </Button>
                                        <Button
                                          variant="outline"
                                          size="sm"
                                          onClick={() => {
                                            setRejectingUserId(null)
                                            setRejectionReasons(prev => {
                                              const newReasons = { ...prev }
                                              delete newReasons[`${event.event_id}-${participant.user_id}`]
                                              return newReasons
                                            })
                                          }}
                                        >
                                          Cancel
                                        </Button>
                                      </div>
                                    ) : (
                                      <>
                                        <Button
                                          variant="primary"
                                          size="sm"
                                          onClick={() => handleApprove(event.event_id, participant.user_id)}
                                        >
                                          Approve
                                        </Button>
                                        <Button
                                          variant="danger"
                                          size="sm"
                                          onClick={() => setRejectingUserId(`${event.event_id}-${participant.user_id}`)}
                                        >
                                          Reject
                                        </Button>
                                      </>
                                    )}
                                  </div>
                                )}
                              </div>
                            </div>
                          )
                        })}
                      </div>
                    )}
                      </>
                    ) : (
                      <>
                        {/* Event Leaderboard and Ranking UI */}
                        {event.created_by === user?.user_id ? (
                          <EventRankingSection event={event} />
                        ) : (
                          <div>
                            <h4 className="font-semibold text-textPrimary mb-4">Event Leaderboard</h4>
                            <p className="text-textSecondary">
                              Only the event creator can rank participants.
                            </p>
                          </div>
                        )}
                      </>
                    )}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}

      <div className="mt-4 text-sm text-gray-500">
        Showing {events.length} event{events.length !== 1 ? 's' : ''}
      </div>
    </Card>
  )
}

export default EventList

