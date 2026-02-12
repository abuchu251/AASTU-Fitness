# AASTU Fitness Platform - Sequence Diagrams

## 1. User Registration & Login Flow

```
┌─────────┐     ┌──────────┐     ┌─────────────┐     ┌──────────┐
│ Browser │     │ Frontend │     │ Auth Service│     │ PostgreSQL│
└────┬────┘     └────┬─────┘     └──────┬──────┘     └─────┬────┘
     │               │                  │                  │
     │ Register Form │                  │                  │
     │──────────────>│                  │                  │
     │               │ POST /register   │                  │
     │               │─────────────────>│                  │
     │               │                  │ INSERT user      │
     │               │                  │─────────────────>│
     │               │                  │     OK           │
     │               │                  │<─────────────────│
     │               │   JWT Token      │                  │
     │               │<─────────────────│                  │
     │  Redirect to  │                  │                  │
     │   Dashboard   │                  │                  │
     │<──────────────│                  │                  │
```

## 2. Workout Submission Flow

```
┌─────────┐     ┌──────────┐     ┌─────────────┐     ┌───────┐     ┌─────────────┐
│ Browser │     │ Frontend │     │Workout Svc  │     │ Redis │     │Achievement  │
└────┬────┘     └────┬─────┘     └──────┬──────┘     └───┬───┘     └──────┬──────┘
     │               │                  │               │                │
     │Submit Workout │                  │               │                │
     │──────────────>│                  │               │                │
     │               │POST /workouts    │               │                │
     │               │─────────────────>│               │                │
     │               │                  │ XADD workout  │                │
     │               │                  │ .recorded     │                │
     │               │                  │──────────────>│                │
     │               │                  │               │ XREAD          │
     │               │                  │               │<───────────────│
     │               │                  │               │                │
     │               │                  │               │ Process &      │
     │               │                  │               │ Award Points   │
     │               │   Workout ID     │               │                │
     │               │<─────────────────│               │                │
     │  Success Msg  │                  │               │                │
     │<──────────────│                  │               │                │
```

## 3. Event/Challenge Creation Flow (HR Admin)

```
┌──────────┐     ┌──────────┐     ┌─────────────┐     ┌──────────┐
│ HR Admin │     │ Frontend │     │Workout Svc  │     │PostgreSQL│
└────┬─────┘     └────┬─────┘     └──────┬──────┘     └─────┬────┘
     │               │                  │                  │
     │ Create Event  │                  │                  │
     │──────────────>│                  │                  │
     │               │POST /events      │                  │
     │               │ event_category:  │                  │
     │               │ "event" or       │                  │
     │               │ "challenge"      │                  │
     │               │─────────────────>│                  │
     │               │                  │ INSERT event     │
     │               │                  │─────────────────>│
     │               │                  │     OK           │
     │               │                  │<─────────────────│
     │               │   Event Created  │                  │
     │               │<─────────────────│                  │
     │  Success Msg  │                  │                  │
     │<──────────────│                  │                  │
```

## 4. Event Participation Flow (Employee)

```
┌──────────┐     ┌──────────┐     ┌─────────────┐     ┌──────────┐
│ Employee │     │ Frontend │     │Workout Svc  │     │PostgreSQL│
└────┬─────┘     └────┬─────┘     └──────┬──────┘     └─────┬────┘
     │               │                  │                  │
     │ Click "Join"  │                  │                  │
     │──────────────>│                  │                  │
     │               │POST /events/     │                  │
     │               │ {id}/join        │                  │
     │               │─────────────────>│                  │
     │               │                  │ INSERT           │
     │               │                  │ participant      │
     │               │                  │─────────────────>│
     │               │                  │                  │
     │               │                  │ If single user,  │
     │               │                  │ auto-rank 1st    │
     │               │                  │─────────────────>│
     │               │   Joined!        │                  │
     │               │<─────────────────│                  │
     │  "✓ Joined"   │                  │                  │
     │<──────────────│                  │                  │
```

## 5. Event Ranking Flow (HR Admin)

```
┌──────────┐     ┌──────────┐     ┌─────────────┐     ┌──────────┐     ┌───────────┐
│ HR Admin │     │ Frontend │     │Workout Svc  │     │PostgreSQL│     │Leaderboard│
└────┬─────┘     └────┬─────┘     └──────┬──────┘     └─────┬────┘     └─────┬─────┘
     │               │                  │                  │                │
     │ Set Rankings  │                  │                  │                │
     │ (1st-10th)    │                  │                  │                │
     │──────────────>│                  │                  │                │
     │               │POST /events/     │                  │                │
     │               │ {id}/rank        │                  │                │
     │               │─────────────────>│                  │
     │               │                  │ UPDATE           │                │
     │               │                  │ positions &      │                │
     │               │                  │ points           │                │
     │               │                  │─────────────────>│                │
     │               │                  │                  │                │
     │               │                  │ When event ends, │                │
     │               │                  │ points added to  │                │
     │               │                  │ overall total    │───────────────>│
     │               │   Rankings Saved │                  │                │
     │               │<─────────────────│                  │                │
     │  Success Msg  │                  │                  │                │
     │<──────────────│                  │                  │                │
```

## 6. Real-time Notification Flow

```
┌─────────┐     ┌──────────┐     ┌───────────────┐     ┌───────┐
│ Browser │     │ Frontend │     │Notification   │     │ Redis │
│         │     │WebSocket │     │   Service     │     │       │
└────┬────┘     └────┬─────┘     └───────┬───────┘     └───┬───┘
     │               │                   │                 │
     │ WS Connect    │                   │                 │
     │──────────────>│                   │                 │
     │               │ Subscribe         │                 │
     │               │──────────────────>│                 │
     │               │                   │                 │
     │               │                   │  XREAD events   │
     │               │                   │<────────────────│
     │               │                   │                 │
     │               │  Push notification│                 │
     │               │<──────────────────│                 │
     │ Toast/Update  │                   │                 │
     │<──────────────│                   │                 │
```

## 7. Leaderboard with User Names Flow

```
┌─────────┐     ┌──────────┐     ┌───────────────┐     ┌─────────────┐
│ Browser │     │ Frontend │     │Leaderboard Svc│     │ Auth Service│
└────┬────┘     └────┬─────┘     └───────┬───────┘     └──────┬──────┘
     │               │                   │                    │
     │ View Leaders  │                   │                    │
     │──────────────>│                   │                    │
     │               │GET /leaderboard   │                    │
     │               │──────────────────>│                    │
     │               │   [user_ids,      │                    │
     │               │    points, rank]  │                    │
     │               │<──────────────────│                    │
     │               │                   │                    │
     │               │ For each user_id: │                    │
     │               │ GET /users/{id}/  │                    │
     │               │ public            │                    │
     │               │───────────────────────────────────────>│
     │               │   {name, email}   │                    │
     │               │<───────────────────────────────────────│
     │               │                   │                    │
     │ Leaderboard   │                   │                    │
     │ with names    │                   │                    │
     │<──────────────│                   │                    │
```

## Points System

### Event Rankings (Competitive Events)
| Position | Points |
|----------|--------|
| 1st | 10 pts |
| 2nd | 9 pts |
| 3rd | 8 pts |
| 4th | 7 pts |
| 5th | 6 pts |
| 6th | 5 pts |
| 7th | 4 pts |
| 8th | 3 pts |
| 9th | 2 pts |
| 10th | 1 pt |

### Achievement Points
- Bronze: 10 pts
- Silver: 25 pts
- Gold: 50 pts

## Event Types

| Type | Category | Description |
|------|----------|-------------|
| Competitive Event | `event` | HR ranks participants, points awarded |
| Company Challenge | `challenge` | Requires HR approval to join |






