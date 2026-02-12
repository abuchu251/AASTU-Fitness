#!/bin/bash
# View Logs for Services
# Usage: ./view-logs.sh [service-name] [namespace]

SERVICE=${1:-""}
NAMESPACE=${2:-fitness-platform}

if [ -z "$SERVICE" ]; then
    echo "📋 Available Services:"
    echo "---------------------"
    kubectl get deployments -n $NAMESPACE -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' | sort
    echo ""
    echo "Usage: ./view-logs.sh <service-name> [namespace]"
    echo "Example: ./view-logs.sh auth-service"
    exit 1
fi

echo "📜 Viewing logs for: $SERVICE"
echo "Namespace: $NAMESPACE"
echo ""

# Check if deployment exists
if ! kubectl get deployment $SERVICE -n $NAMESPACE &> /dev/null; then
    echo "❌ Deployment '$SERVICE' not found in namespace '$NAMESPACE'"
    exit 1
fi

# Get pod name
POD=$(kubectl get pods -n $NAMESPACE -l app=$SERVICE -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)

if [ -z "$POD" ]; then
    echo "❌ No pods found for deployment '$SERVICE'"
    exit 1
fi

echo "Pod: $POD"
echo "Press Ctrl+C to stop"
echo ""

# Follow logs
kubectl logs -n $NAMESPACE -f deployment/$SERVICE

