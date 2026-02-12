# Multi-stage build for React frontend

# Stage 1: Build
FROM node:18-alpine AS builder

WORKDIR /app

# Accept build arguments for Vite environment variables
ARG VITE_WORKOUT_API_URL
ARG VITE_ACHIEVEMENT_API_URL
ARG VITE_LEADERBOARD_API_URL
ARG VITE_NOTIFICATION_API_URL
ARG VITE_AUTH_API_URL
ARG VITE_REQUEST_TIMEOUT
ARG VITE_WS_URL
ARG VITE_APP_NAME

# Copy package files
COPY package.json package-lock.json* ./

# Install dependencies
# Use npm ci if package-lock.json exists, otherwise use npm install
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

# Set as environment variables for Vite build
ENV VITE_WORKOUT_API_URL=$VITE_WORKOUT_API_URL
ENV VITE_ACHIEVEMENT_API_URL=$VITE_ACHIEVEMENT_API_URL
ENV VITE_LEADERBOARD_API_URL=$VITE_LEADERBOARD_API_URL
ENV VITE_NOTIFICATION_API_URL=$VITE_NOTIFICATION_API_URL
ENV VITE_AUTH_API_URL=$VITE_AUTH_API_URL
ENV VITE_REQUEST_TIMEOUT=$VITE_REQUEST_TIMEOUT
ENV VITE_WS_URL=$VITE_WS_URL
ENV VITE_APP_NAME=$VITE_APP_NAME

# Copy source code
COPY . .

# Build the application
RUN npm run build

# Stage 2: Production
FROM nginx:alpine

# Copy built files from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port
EXPOSE 80

# Start nginx
CMD ["nginx", "-g", "daemon off;"]
