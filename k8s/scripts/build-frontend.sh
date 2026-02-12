#!/bin/bash
# Build Frontend with Kubernetes Service URLs
# Usage: ./build-frontend.sh [registry] [tag] [ingress-host]

set -e

REGISTRY=${1:-"localhost:5000"}
TAG=${2:-"latest"}
INGRESS_HOST=${3:-"fitness-platform.local"}  # Your ingress domain

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

echo "🎨 Building Frontend for Kubernetes"
echo "Registry: $REGISTRY"
echo "Tag: $TAG"
echo "Ingress Host: $INGRESS_HOST"
echo ""

# Determine API URLs based on ingress or service names
# If using ingress, use ingress URLs; otherwise use service names
if [ "$INGRESS_HOST" != "fitness-platform.local" ]; then
    # Using ingress
    API_BASE="http://$INGRESS_HOST"
    WS_BASE="ws://$INGRESS_HOST"
    WORKOUT_API_URL="$API_BASE/api/workouts"
    ACHIEVEMENT_API_URL="$API_BASE/api/achievements"
    LEADERBOARD_API_URL="$API_BASE/api/leaderboard"
    NOTIFICATION_API_URL="$API_BASE/api/notifications"
    AUTH_API_URL="$API_BASE/api/auth"
    WS_URL="$WS_BASE/ws"
else
    # Using service names (for development/testing)
    WORKOUT_API_URL="http://workout-ingest-service.fitness-platform.svc.cluster.local:8010"
    ACHIEVEMENT_API_URL="http://achievement-engine.fitness-platform.svc.cluster.local:8011"
    LEADERBOARD_API_URL="http://analytics-leaderboard-service.fitness-platform.svc.cluster.local:8020"
    NOTIFICATION_API_URL="http://notification-service.fitness-platform.svc.cluster.local:8030"
    AUTH_API_URL="http://auth-service.fitness-platform.svc.cluster.local:8012"
    WS_URL="ws://notification-service.fitness-platform.svc.cluster.local:8030/ws"
fi

echo "📝 Build Configuration:"
echo "  WORKOUT_API_URL: $WORKOUT_API_URL"
echo "  ACHIEVEMENT_API_URL: $ACHIEVEMENT_API_URL"
echo "  LEADERBOARD_API_URL: $LEADERBOARD_API_URL"
echo "  NOTIFICATION_API_URL: $NOTIFICATION_API_URL"
echo "  AUTH_API_URL: $AUTH_API_URL"
echo "  WS_URL: $WS_URL"
echo ""

cd "$FRONTEND_DIR"

echo "🔨 Building frontend image..."
docker build \
  --build-arg VITE_WORKOUT_API_URL="$WORKOUT_API_URL" \
  --build-arg VITE_ACHIEVEMENT_API_URL="$ACHIEVEMENT_API_URL" \
  --build-arg VITE_LEADERBOARD_API_URL="$LEADERBOARD_API_URL" \
  --build-arg VITE_NOTIFICATION_API_URL="$NOTIFICATION_API_URL" \
  --build-arg VITE_AUTH_API_URL="$AUTH_API_URL" \
  --build-arg VITE_WS_URL="$WS_URL" \
  --build-arg VITE_APP_NAME="Fitness Challenge Platform" \
  -t "$REGISTRY/frontend:$TAG" \
  .

echo "✅ Frontend image built: $REGISTRY/frontend:$TAG"
echo ""

if [ "$REGISTRY" != "localhost:5000" ] || docker ps | grep -q registry; then
    echo "📤 Pushing frontend image..."
    docker push "$REGISTRY/frontend:$TAG"
    echo "✅ Frontend image pushed"
else
    echo "⏭️  Skipping push (local registry not running)"
fi

echo ""
echo "📝 Update k8s/frontend/frontend.yaml:"
echo "   image: $REGISTRY/frontend:$TAG"
echo ""

