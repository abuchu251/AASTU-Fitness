# AASTU Fitness Platform - Architecture Overview

## System Architecture

```
                                    ┌─────────────────────────────────────────────────────────────┐
                                    │                        FRONTEND                             │
                                    │                    React + TypeScript                        │
                                    │                      Port: 3000                             │
                                    │  ┌─────────┐ ┌──────────┐ ┌───────────┐ ┌──────────────┐   │
                                    │  │Dashboard│ │ Workouts │ │Leaderboard│ │ Achievements │   │
                                    │  └─────────┘ └──────────┘ └───────────┘ └──────────────┘   │
                                    │  ┌─────────┐ ┌──────────┐ ┌───────────┐ ┌──────────────┐   │
                                    │  │ Events  │ │ Profile  │ │  Notifs   │ │    Login     │   │
                                    │  └─────────┘ └──────────┘ └───────────┘ └──────────────┘   │
                                    └─────────────────────────────┬───────────────────────────────┘
                                                                  │
                                                                  │ HTTP/WebSocket
                                                                  ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                         NGINX (Reverse Proxy)                                        │
│                                            Port: 3000                                                │
└────────────────┬────────────────┬────────────────┬────────────────┬────────────────┬────────────────┘
                 │                │                │                │                │
                 ▼                ▼                ▼                ▼                ▼
         ┌───────────────┐ ┌───────────────┐ ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
         │  Auth Service │ │ Workout Svc   │ │Achievement Svc│ │Leaderboard Svc│ │Notification   │
         │   Port: 8012  │ │  Port: 8010   │ │  Port: 8011   │ │  Port: 8020   │ │  Port: 8030   │
         │               │ │               │ │               │ │               │ │               │
         │ • Login       │ │ • Workouts    │ │ • Badges      │ │ • Rankings    │ │ • WebSocket   │
         │ • Register    │ │ • Events      │ │ • Points      │ │ • Top Users   │ │ • Push Notifs │
         │ • JWT Tokens  │ │ • Challenges  │ │ • Milestones  │ │ • Aggregation │ │ • History     │
         │ • Profiles    │ │ • Participants│ │               │ │               │ │               │
         └───────┬───────┘ └───────┬───────┘ └───────┬───────┘ └───────┬───────┘ └───────┬───────┘
                 │                │                │                │                │
                 ▼                ▼                ▼                ▼                ▼
         ┌───────────────┐ ┌───────────────┐ ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
         │  PostgreSQL   │ │  PostgreSQL   │ │  PostgreSQL   │ │  PostgreSQL   │ │  PostgreSQL   │
         │  postgres-auth│ │postgres-workout│ │postgres-achiev│ │postgres-leader│ │postgres-notif │
         │   Port: 5436  │ │  Port: 5432   │ │  Port: 5433   │ │  Port: 5434   │ │  Port: 5435   │
         └───────────────┘ └───────────────┘ └───────────────┘ └───────────────┘ └───────────────┘
                                    │                │                │
                                    │                │                │
                                    ▼                ▼                ▼
                          ┌─────────────────────────────────────────────────┐
                          │              REDIS STREAMS                       │
                          │                Port: 6379                        │
                          │                                                  │
                          │  Streams:                                        │
                          │  • workouts (workout.recorded events)            │
                          │  • achievements (achievement.unlocked events)    │
                          │  • notifications                                 │
                          │                                                  │
                          │  Consumer Groups:                                │
                          │  • achievement-engine-group                      │
                          │  • leaderboard-group                             │
                          │  • notification-group                            │
                          └─────────────────────────────────────────────────┘
```

## Data Flow

### 1. Workout Submission
```
User → Frontend → Workout Service → PostgreSQL
                        ↓
                  Redis Stream (workout.recorded)
                        ↓
            ┌───────────┴───────────┐
            ↓                       ↓
   Achievement Engine      Notification Service
            ↓                       ↓
   Redis (achievement.unlocked)   WebSocket Push
            ↓
   Leaderboard Service
```

### 2. Event/Challenge Flow
```
HR Admin creates event/challenge
            ↓
     Workout Service stores in DB
            ↓
     Employees see events (category: "event")
     or challenges (category: "challenge")
            ↓
     Employee joins → participant record created
            ↓
     HR Admin ranks participants (events only)
            ↓
     Points awarded: 1st=10, 2nd=9, ..., 10th=1
```

## Database Schemas

### Auth Service (postgres-auth)
```sql
users
├── user_id (PK)
├── email (UNIQUE)
├── hashed_password
├── name
├── role (employee/hr_admin)
├── department
├── is_active
└── created_at
```

### Workout Service (postgres-workout)
```sql
workouts                      events
├── workout_id (PK)           ├── event_id (PK)
├── user_id                   ├── title
├── type                      ├── description
├── duration                  ├── event_category (event/challenge)
├── distance                  ├── type (individual/team)
├── calories                  ├── status
├── status                    ├── start_date
└── created_at                ├── end_date
                              ├── created_by
                              └── created_at

event_participants
├── participant_id (PK)
├── event_id (FK)
├── user_id
├── position (1-10 for rankings)
├── points (10-1 based on position)
├── status (active/withdrawn)
└── joined_at
```

### Achievement Service (postgres-achievement)
```sql
achievements
├── achievement_id (PK)
├── user_id
├── type
├── level (bronze/silver/gold)
├── points
├── reason
└── created_at
```

### Leaderboard Service (postgres-leaderboard)
```sql
leaderboard
├── leaderboard_id (PK)
├── user_id
├── total_points
├── rank
└── updated_at
```

### Notification Service (postgres-notification)
```sql
notifications
├── notification_id (PK)
├── user_id
├── type
├── payload (JSON)
├── status
└── created_at
```

## Technology Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 18, TypeScript, Redux Toolkit, Tailwind CSS |
| API Gateway | Nginx |
| Backend | Python 3.11, FastAPI |
| Database | PostgreSQL 15 |
| Message Broker | Redis 7 Streams |
| Authentication | JWT (python-jose) |
| Containerization | Docker, Docker Compose |

## Ports Summary

| Service | Port |
|---------|------|
| Frontend (Nginx) | 3000 |
| Workout Ingest Service | 8010 |
| Achievement Engine | 8011 |
| Auth Service | 8012 |
| Leaderboard Service | 8020 |
| Notification Service | 8030 |
| Redis | 6379 |
| PostgreSQL (Workout) | 5432 |
| PostgreSQL (Achievement) | 5433 |
| PostgreSQL (Leaderboard) | 5434 |
| PostgreSQL (Notification) | 5435 |
| PostgreSQL (Auth) | 5436 |






