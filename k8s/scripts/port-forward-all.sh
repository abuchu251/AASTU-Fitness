#!/bin/bash
# Port Forward All Services for Local Development
# Usage: ./port-forward-all.sh [namespace]

set -e

NAMESPACE=${1:-fitness-platform}

echo "🔌 Setting up port forwarding for all services..."
echo "Namespace: $NAMESPACE"
echo ""

# Kill existing port forwards
echo "🧹 Cleaning up existing port forwards..."
pkill -f "kubectl port-forward" || true
sleep 2

# Function to port forward in background
port_forward() {
    local service=$1
    local port=$2
    local target_port=$3
    
    echo "🔌 Forwarding $service: localhost:$port -> $service:$target_port"
    kubectl port-forward -n $NAMESPACE svc/$service $port:$target_port > /dev/null 2>&1 &
    sleep 1
}

# Port forward services
port_forward "frontend" 3000 80
port_forward "auth-service" 8012 8012
port_forward "workout-ingest-service" 8010 8010
port_forward "achievement-engine" 8011 8011
port_forward "analytics-leaderboard-service" 8020 8020
port_forward "notification-service" 8030 8030
port_forward "rabbitmq-management" 15672 15672

echo ""
echo "✅ Port forwarding set up!"
echo ""
echo "📋 Access URLs:"
echo "   Frontend:              http://localhost:3000"
echo "   Auth Service:          http://localhost:8012"
echo "   Workout Service:       http://localhost:8010"
echo "   Achievement Service:   http://localhost:8011"
echo "   Leaderboard Service:   http://localhost:8020"
echo "   Notification Service: http://localhost:8030"
echo "   RabbitMQ Management:   http://localhost:15672 (admin/admin)"
echo ""
echo "⚠️  Press Ctrl+C to stop all port forwards"
echo ""

# Wait for interrupt
trap "echo ''; echo '🛑 Stopping port forwards...'; pkill -f 'kubectl port-forward'; exit" INT
wait

