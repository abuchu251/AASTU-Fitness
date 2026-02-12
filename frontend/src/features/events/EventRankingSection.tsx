import { useEffect, useState } from 'react'
import { eventApi } from '@/services/api/events'
import { API_URLS } from '@/services/api/client'
import { Spinner, Button, Select, Badge, useToast } from '@/components/common'
import type { Event, EventParticipant, EventLeaderboardEntry, UpdateRankingsRequest } from '@/types/event'

interface EventRankingSectionProps {
  event: Event
}

const EventRankingSection = ({ event }: EventRankingSectionProps) => {
  const { showToast } = useToast()
  const [participants, setParticipants] = useState<EventParticipant[]>([])
  const [leaderboard, setLeaderboard] = useState<EventLeaderboardEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [loadingLeaderboard, setLoadingLeaderboard] = useState(false)
  const [userNames, setUserNames] = useState<Record<string, string>>({})
  const [rankings, setRankings] = useState<Record<string, number>>({}) // user_id -> position
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    loadParticipants()
    loadLeaderboard()
  }, [event.event_id])

  const loadParticipants = async () => {
    try {
      setLoading(true)
      const participantsData = await eventApi.getEventParticipants(event.event_id)
      setParticipants(participantsData)
      
      // Initialize rankings from existing positions
      const initialRankings: Record<string, number> = {}
      participantsData.forEach((p: any) => {
        if (p.position) {
          initialRankings[p.user_id] = p.position
        }
      })
      setRankings(initialRankings)
      
      // Fetch user names using public endpoint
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
      showToast(err.response?.data?.detail || 'Failed to load participants', 'error')
    } finally {
      setLoading(false)
    }
  }

  const loadLeaderboard = async () => {
    try {
      setLoadingLeaderboard(true)
      const data = await eventApi.getEventLeaderboard(event.event_id)
      setLeaderboard(data)
    } catch (err: any) {
      console.error('Failed to load leaderboard:', err)
    } finally {
      setLoadingLeaderboard(false)
    }
  }

  const handlePositionChange = (userId: string, position: number) => {
    setRankings(prev => ({
      ...prev,
      [userId]: position
    }))
  }

  const handleSaveRankings = async () => {
    // Validate rankings
    const positions = Object.values(rankings).filter(p => p > 0)
    if (positions.length === 0) {
      showToast('Please assign at least one position', 'error')
      return
    }

    // Check for duplicate positions
    const uniquePositions = new Set(positions)
    if (positions.length !== uniquePositions.size) {
      showToast('Each position can only be assigned to one participant', 'error')
      return
    }

    // Check positions are 1-10
    if (positions.some(p => p < 1 || p > 10)) {
      showToast('Positions must be between 1 and 10', 'error')
      return
    }

    try {
      setSaving(true)
      const rankingsRequest: UpdateRankingsRequest = {
        rankings: Object.entries(rankings)
          .filter(([_, pos]) => pos > 0)
          .map(([user_id, position]) => ({
            user_id,
            position: position as number
          }))
      }

      await eventApi.rankParticipants(event.event_id, rankingsRequest)
      showToast('Rankings saved successfully!', 'success')
      await loadParticipants()
      await loadLeaderboard()
    } catch (err: any) {
      showToast(err.response?.data?.detail || 'Failed to save rankings', 'error')
    } finally {
      setSaving(false)
    }
  }

  const getPointsForPosition = (position: number) => {
    if (position < 1 || position > 10) return 0
    return 11 - position // 1st = 10, 2nd = 9, ..., 10th = 1
  }

  const positionOptions = Array.from({ length: 10 }, (_, i) => ({
    value: (i + 1).toString(),
    label: `${i + 1}${i === 0 ? 'st' : i === 1 ? 'nd' : i === 2 ? 'rd' : 'th'} Place`
  }))

  if (loading) {
    return (
      <div className="flex justify-center py-4">
        <Spinner />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Current Leaderboard */}
      <div>
        <h5 className="font-semibold text-textPrimary mb-3">Current Leaderboard (Top 10)</h5>
        {loadingLeaderboard ? (
          <div className="flex justify-center py-4">
            <Spinner />
          </div>
        ) : leaderboard.length === 0 ? (
          <p className="text-textSecondary text-sm">No rankings yet. Rank participants below.</p>
        ) : (
          <div className="space-y-2">
            {leaderboard.map((entry, index) => (
              <div
                key={entry.user_id}
                className="flex items-center justify-between p-3 bg-surface rounded-lg border border-border"
              >
                <div className="flex items-center gap-3">
                  <Badge className={index === 0 ? 'bg-yellow-500 text-white' : index === 1 ? 'bg-gray-400 text-white' : index === 2 ? 'bg-orange-600 text-white' : 'bg-surfaceAlt text-textSecondary'}>
                    {entry.position || index + 1}
                  </Badge>
                  <span className="font-medium text-textPrimary">
                    {userNames[entry.user_id] || entry.user_id}
                  </span>
                </div>
                <div className="text-right">
                  <div className="font-semibold text-textPrimary">{entry.points || 0} pts</div>
                  {entry.ranked_at && (
                    <div className="text-xs text-textSecondary">
                      {new Date(entry.ranked_at).toLocaleDateString()}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Ranking Interface */}
      <div>
        <h5 className="font-semibold text-textPrimary mb-3">Rank Participants</h5>
        <p className="text-sm text-textSecondary mb-4">
          Assign positions 1-10 to participants. Points: 1st = 10, 2nd = 9, ..., 10th = 1
        </p>
        
        {participants.length === 0 ? (
          <p className="text-textSecondary text-sm">No participants yet.</p>
        ) : (
          <div className="space-y-3">
            {participants.map((participant: any) => {
              const userName = userNames[participant.user_id] || participant.user_id
              const currentPosition = rankings[participant.user_id] || participant.position || 0
              const points = currentPosition > 0 ? getPointsForPosition(currentPosition) : 0

              return (
                <div
                  key={participant.participant_id}
                  className="flex items-center justify-between p-3 bg-surface rounded-lg border border-border"
                >
                  <div className="flex-1">
                    <div className="font-medium text-textPrimary">{userName}</div>
                    <div className="text-sm text-textSecondary">
                      Joined: {new Date(participant.joined_at).toLocaleDateString()}
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <Select
                      value={currentPosition.toString()}
                      onChange={(e) => handlePositionChange(participant.user_id, parseInt(e.target.value) || 0)}
                      options={[
                        { value: '0', label: 'Unranked' },
                        ...positionOptions
                      ]}
                      className="w-40"
                    />
                    {currentPosition > 0 && (
                      <div className="text-right min-w-[60px]">
                        <div className="font-semibold text-primary">{points} pts</div>
                        <div className="text-xs text-textSecondary">
                          {currentPosition}{currentPosition === 1 ? 'st' : currentPosition === 2 ? 'nd' : currentPosition === 3 ? 'rd' : 'th'}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        )}

        {participants.length > 0 && (
          <div className="mt-4 flex justify-end">
            <Button
              variant="primary"
              onClick={handleSaveRankings}
              isLoading={saving}
              disabled={saving}
            >
              Save Rankings
            </Button>
          </div>
        )}
      </div>
    </div>
  )
}

export default EventRankingSection

