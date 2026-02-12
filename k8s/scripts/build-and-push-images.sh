#!/bin/bash
# Build and Push Docker Images Script
# Usage: ./build-and-push-images.sh [registry] [tag]

set -e

REGISTRY=${1:-"localhost:5000"}  # Default to local registry
TAG=${2:-"latest"}
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

echo "🐳 Building and Pushing Docker Images"
echo "Registry: $REGISTRY"
echo "Tag: $TAG"
echo ""

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed or not in PATH"
    exit 1
fi

# Services to build
SERVICES=(
    "auth-service"
    "workout-ingest-service"
    "achievement-engine"
    "analytics-leaderboard-service"
    "notification-service"
    "frontend"
)

echo "📦 Building images..."
echo ""

for SERVICE in "${SERVICES[@]}"; do
    SERVICE_DIR="$PROJECT_ROOT/${SERVICE//-/_}"
    
    # Handle frontend differently
    if [ "$SERVICE" == "frontend" ]; then
        SERVICE_DIR="$PROJECT_ROOT/frontend"
    fi
    
    if [ ! -d "$SERVICE_DIR" ]; then
        echo "⚠️  Directory not found: $SERVICE_DIR"
        continue
    fi
    
    IMAGE_NAME="$REGISTRY/$SERVICE:$TAG"
    
    echo "🔨 Building $SERVICE..."
    cd "$SERVICE_DIR"
    docker build -t "$IMAGE_NAME" .
    
    if [ "$REGISTRY" != "localhost:5000" ] || docker ps | grep -q registry; then
        echo "📤 Pushing $SERVICE..."
        docker push "$IMAGE_NAME"
    else
        echo "⏭️  Skipping push (local registry not running)"
    fi
    
    echo "✅ $SERVICE done"
    echo ""
done

echo "✅ All images built!"
echo ""
echo "📝 Update image references in k8s/services/*.yaml and k8s/frontend/frontend.yaml"
echo "   Replace: event_driven_fitness_platform_new-<service>:latest"
echo "   With: $REGISTRY/<service>:$TAG"
echo ""

