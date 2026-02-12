#!/bin/bash
# Update Image References in Kubernetes Manifests
# Usage: ./update-image-references.sh [registry] [tag]

set -e

REGISTRY=${1:-"localhost:5000"}
TAG=${2:-"latest"}
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
K8S_DIR="$(dirname "$SCRIPT_DIR")"

echo "🔄 Updating Image References"
echo "Registry: $REGISTRY"
echo "Tag: $TAG"
echo ""

# Services mapping
declare -A SERVICES=(
    ["auth-service"]="auth-service"
    ["workout-ingest-service"]="workout-ingest-service"
    ["achievement-engine"]="achievement-engine"
    ["analytics-leaderboard-service"]="analytics-leaderboard-service"
    ["notification-service"]="notification-service"
    ["frontend"]="frontend"
)

# Update service deployments
for SERVICE_FILE in "${!SERVICES[@]}"; do
    SERVICE_NAME="${SERVICES[$SERVICE_FILE]}"
    IMAGE_NAME="$REGISTRY/$SERVICE_NAME:$TAG"
    
    if [ "$SERVICE_FILE" == "frontend" ]; then
        FILE="$K8S_DIR/frontend/frontend.yaml"
    else
        FILE="$K8S_DIR/services/$SERVICE_FILE.yaml"
    fi
    
    if [ -f "$FILE" ]; then
        echo "📝 Updating $SERVICE_FILE..."
        
        # Use sed to replace image (works on both Linux and macOS with different sed syntax)
        if [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS
            sed -i '' "s|image:.*$SERVICE_NAME.*|image: $IMAGE_NAME|g" "$FILE"
        else
            # Linux
            sed -i "s|image:.*$SERVICE_NAME.*|image: $IMAGE_NAME|g" "$FILE"
        fi
        
        echo "   ✅ Updated to: $IMAGE_NAME"
    else
        echo "   ⚠️  File not found: $FILE"
    fi
done

echo ""
echo "✅ Image references updated!"
echo ""
echo "📋 Summary of changes:"
for SERVICE_FILE in "${!SERVICES[@]}"; do
    SERVICE_NAME="${SERVICES[$SERVICE_FILE]}"
    echo "   $SERVICE_NAME -> $REGISTRY/$SERVICE_NAME:$TAG"
done
echo ""

