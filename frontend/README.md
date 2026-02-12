# AASTU Fitness - Frontend

React-based frontend for the AASTU Fitness Challenge Platform.

## Tech Stack

- **React 18** with TypeScript
- **Redux Toolkit** for state management
- **React Router** for navigation
- **Tailwind CSS** for styling
- **Axios** for API calls
- **WebSocket** for real-time notifications
- **Vite** for build tooling

## Features

- 📊 Dashboard with stats overview
- 🏋️ Workout submission and tracking
- 🎯 Events and challenges management
- 🏆 Leaderboard with user names
- ⭐ Achievements display
- 🔔 Real-time notifications
- 👤 Profile management
- 🔐 JWT authentication

## Running with Docker

```bash
# From project root
docker-compose up -d frontend
```

Access at: http://localhost:3000

## Development

```bash
# Install dependencies
npm install

# Start dev server
npm run dev

# Build for production
npm run build
```

## Project Structure

```
src/
├── components/       # Reusable UI components
│   ├── common/       # Button, Card, Input, etc.
│   ├── layout/       # Header, Sidebar, Layout
│   └── auth/         # ProtectedRoute
├── features/         # Feature modules
│   ├── achievements/ # AchievementsGrid
│   ├── events/       # EventList, EventForm, EventRankingSection
│   ├── leaderboard/  # LeaderboardTable, LeaderboardCard
│   ├── notifications/# NotificationCenter
│   └── workouts/     # WorkoutForm, WorkoutsList
├── pages/            # Page components
├── services/         # API and WebSocket services
├── store/            # Redux store and slices
├── types/            # TypeScript interfaces
└── hooks/            # Custom React hooks
```

## Environment Variables

Set in `docker-compose.yml` build args:
- `VITE_WORKOUT_API_URL` - Workout service URL
- `VITE_ACHIEVEMENT_API_URL` - Achievement service URL
- `VITE_LEADERBOARD_API_URL` - Leaderboard service URL
- `VITE_NOTIFICATION_API_URL` - Notification service URL
- `VITE_AUTH_API_URL` - Auth service URL
- `VITE_WS_URL` - WebSocket URL






