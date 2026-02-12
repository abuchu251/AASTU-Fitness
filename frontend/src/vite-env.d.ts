/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_WORKOUT_API_URL: string
  readonly VITE_ACHIEVEMENT_API_URL: string
  readonly VITE_LEADERBOARD_API_URL: string
  readonly VITE_NOTIFICATION_API_URL: string
  readonly VITE_WS_URL?: string
  readonly VITE_APP_NAME: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}










