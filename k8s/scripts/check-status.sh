#!/bin/bash
# Status Check Script
# Usage: ./check-status.sh [namespace]

NAMESPACE=${1:-fitness-platform}

echo "📊 Fitness Platform Status Check"
echo "================================="
echo "Namespace: $NAMESPACE"
echo ""

echo "📦 Pods Status:"
echo "---------------"
kubectl get pods -n $NAMESPACE -o wide
echo ""

echo "🔌 Services:"
echo "-----------"
kubectl get svc -n $NAMESPACE
echo ""

echo "💾 Persistent Volumes:"
echo "---------------------"
kubectl get pvc -n $NAMESPACE
echo ""

echo "🌐 Ingress:"
echo "----------"
kubectl get ingress -n $NAMESPACE
echo ""

echo "📈 Resource Usage:"
echo "------------------"
if command -v kubectl &> /dev/null && kubectl top pods -n $NAMESPACE &> /dev/null; then
    kubectl top pods -n $NAMESPACE
else
    echo "⚠️  Metrics server not available"
fi
echo ""

echo "🔍 Pods Not Ready:"
echo "-----------------"
NOT_READY=$(kubectl get pods -n $NAMESPACE --field-selector=status.phase!=Running --no-headers 2>/dev/null | wc -l)
if [ "$NOT_READY" -gt 0 ]; then
    kubectl get pods -n $NAMESPACE --field-selector=status.phase!=Running
    echo ""
    echo "⚠️  Some pods are not running. Check logs with:"
    echo "   kubectl logs -n $NAMESPACE <pod-name>"
else
    echo "✅ All pods are running"
fi
echo ""

echo "📋 Recent Events:"
echo "----------------"
kubectl get events -n $NAMESPACE --sort-by='.lastTimestamp' | tail -10
echo ""

