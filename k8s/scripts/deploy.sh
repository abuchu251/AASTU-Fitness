#!/bin/bash
# Kubernetes Deployment Script
# Usage: ./deploy.sh [namespace]

set -e

NAMESPACE=${1:-fitness-platform}
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
K8S_DIR="$(dirname "$SCRIPT_DIR")"

echo "🚀 Deploying Fitness Platform to Kubernetes..."
echo "Namespace: $NAMESPACE"
echo ""

# Check if kubectl is available
if ! command -v kubectl &> /dev/null; then
    echo "❌ kubectl is not installed or not in PATH"
    exit 1
fi

# Check if cluster is accessible
if ! kubectl cluster-info &> /dev/null; then
    echo "❌ Cannot connect to Kubernetes cluster"
    exit 1
fi

echo "✅ Kubernetes cluster is accessible"
echo ""

# Step 1: Create namespace
echo "📦 Step 1: Creating namespace..."
kubectl apply -f "$K8S_DIR/namespace.yaml"
kubectl wait --for=condition=Active namespace/$NAMESPACE --timeout=30s || true
echo "✅ Namespace created"
echo ""

# Step 2: Create secrets
echo "🔐 Step 2: Creating secrets..."
echo "⚠️  WARNING: Make sure to update secrets/app-secrets.yaml with production values!"
read -p "Continue with secrets deployment? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    kubectl apply -f "$K8S_DIR/secrets/app-secrets.yaml"
    echo "✅ Secrets created"
else
    echo "⏭️  Skipping secrets (you can deploy them manually later)"
fi
echo ""

# Step 3: Create configmaps
echo "⚙️  Step 3: Creating configmaps..."
kubectl apply -f "$K8S_DIR/configmaps/"
echo "✅ ConfigMaps created"
echo ""

# Step 4: Deploy databases
echo "🗄️  Step 4: Deploying databases..."
kubectl apply -f "$K8S_DIR/databases/"
echo "⏳ Waiting for databases to be ready..."
kubectl wait --for=condition=ready pod -l app=postgres-workout -n $NAMESPACE --timeout=300s || true
kubectl wait --for=condition=ready pod -l app=postgres-achievement -n $NAMESPACE --timeout=300s || true
kubectl wait --for=condition=ready pod -l app=postgres-leaderboard -n $NAMESPACE --timeout=300s || true
kubectl wait --for=condition=ready pod -l app=postgres-notification -n $NAMESPACE --timeout=300s || true
kubectl wait --for=condition=ready pod -l app=postgres-auth -n $NAMESPACE --timeout=300s || true
echo "✅ Databases deployed"
echo ""

# Step 5: Deploy infrastructure
echo "🔧 Step 5: Deploying infrastructure (RabbitMQ, Redis)..."
kubectl apply -f "$K8S_DIR/infrastructure/"
echo "⏳ Waiting for RabbitMQ to be ready..."
kubectl wait --for=condition=ready pod -l app=rabbitmq -n $NAMESPACE --timeout=300s || true
echo "✅ Infrastructure deployed"
echo ""

# Step 6: Deploy backend services
echo "🚀 Step 6: Deploying backend services..."
kubectl apply -f "$K8S_DIR/services/"
echo "⏳ Waiting for services to be ready..."
sleep 10
echo "✅ Backend services deployed"
echo ""

# Step 7: Deploy frontend
echo "🎨 Step 7: Deploying frontend..."
kubectl apply -f "$K8S_DIR/frontend/"
echo "✅ Frontend deployed"
echo ""

# Step 8: Deploy ingress
echo "🌐 Step 8: Deploying ingress..."
kubectl apply -f "$K8S_DIR/ingress/"
echo "✅ Ingress deployed"
echo ""

# Summary
echo "📊 Deployment Summary"
echo "===================="
kubectl get pods -n $NAMESPACE
echo ""
kubectl get svc -n $NAMESPACE
echo ""
kubectl get ingress -n $NAMESPACE
echo ""

echo "✅ Deployment complete!"
echo ""
echo "📝 Next steps:"
echo "1. Check pod status: kubectl get pods -n $NAMESPACE"
echo "2. View logs: kubectl logs -n $NAMESPACE deployment/<service-name>"
echo "3. Port forward for testing:"
echo "   - Frontend: kubectl port-forward -n $NAMESPACE svc/frontend 3000:80"
echo "   - RabbitMQ UI: kubectl port-forward -n $NAMESPACE svc/rabbitmq-management 15672:15672"
echo "4. Access RabbitMQ Management: http://localhost:15672 (admin/admin)"
echo ""

