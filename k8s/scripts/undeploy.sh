#!/bin/bash
# Kubernetes Undeployment Script
# Usage: ./undeploy.sh [namespace]

set -e

NAMESPACE=${1:-fitness-platform}
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
K8S_DIR="$(dirname "$SCRIPT_DIR")"

echo "🗑️  Undeploying Fitness Platform from Kubernetes..."
echo "Namespace: $NAMESPACE"
echo ""

read -p "⚠️  This will delete ALL resources in namespace '$NAMESPACE'. Are you sure? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "❌ Undeployment cancelled"
    exit 1
fi

echo "Deleting resources..."
echo ""

# Delete in reverse order
echo "🌐 Deleting ingress..."
kubectl delete -f "$K8S_DIR/ingress/" --ignore-not-found=true || true

echo "🎨 Deleting frontend..."
kubectl delete -f "$K8S_DIR/frontend/" --ignore-not-found=true || true

echo "🚀 Deleting backend services..."
kubectl delete -f "$K8S_DIR/services/" --ignore-not-found=true || true

echo "🔧 Deleting infrastructure..."
kubectl delete -f "$K8S_DIR/infrastructure/" --ignore-not-found=true || true

echo "🗄️  Deleting databases..."
kubectl delete -f "$K8S_DIR/databases/" --ignore-not-found=true || true

echo "⚙️  Deleting configmaps..."
kubectl delete -f "$K8S_DIR/configmaps/" --ignore-not-found=true || true

echo "🔐 Deleting secrets..."
kubectl delete -f "$K8S_DIR/secrets/" --ignore-not-found=true || true

echo "📦 Deleting namespace..."
kubectl delete namespace $NAMESPACE --ignore-not-found=true || true

echo ""
echo "✅ Undeployment complete!"
echo ""
echo "ℹ️  Note: PersistentVolumes are NOT deleted automatically."
echo "   To delete them manually, run:"
echo "   kubectl delete pvc -n $NAMESPACE --all"

