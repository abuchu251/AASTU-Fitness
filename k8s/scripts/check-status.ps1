# Status Check Script for PowerShell
# Usage: .\check-status.ps1 [namespace]

param(
    [string]$Namespace = "fitness-platform"
)

Write-Host "📊 Fitness Platform Status Check" -ForegroundColor Cyan
Write-Host "=================================" -ForegroundColor Cyan
Write-Host "Namespace: $Namespace" -ForegroundColor Yellow
Write-Host ""

Write-Host "📦 Pods Status:" -ForegroundColor Cyan
Write-Host "---------------" -ForegroundColor Cyan
kubectl get pods -n $Namespace -o wide
Write-Host ""

Write-Host "🔌 Services:" -ForegroundColor Cyan
Write-Host "-----------" -ForegroundColor Cyan
kubectl get svc -n $Namespace
Write-Host ""

Write-Host "💾 Persistent Volumes:" -ForegroundColor Cyan
Write-Host "---------------------" -ForegroundColor Cyan
kubectl get pvc -n $Namespace
Write-Host ""

Write-Host "🌐 Ingress:" -ForegroundColor Cyan
Write-Host "----------" -ForegroundColor Cyan
kubectl get ingress -n $Namespace
Write-Host ""

Write-Host "📈 Resource Usage:" -ForegroundColor Cyan
Write-Host "------------------" -ForegroundColor Cyan
try {
    kubectl top pods -n $Namespace 2>&1 | Out-Null
    kubectl top pods -n $Namespace
} catch {
    Write-Host "⚠️  Metrics server not available" -ForegroundColor Yellow
}
Write-Host ""

Write-Host "🔍 Pods Not Ready:" -ForegroundColor Cyan
Write-Host "-----------------" -ForegroundColor Cyan
$notReady = kubectl get pods -n $Namespace --field-selector=status.phase!=Running --no-headers 2>$null
if ($notReady) {
    kubectl get pods -n $Namespace --field-selector=status.phase!=Running
    Write-Host ""
    Write-Host "⚠️  Some pods are not running. Check logs with:" -ForegroundColor Yellow
    Write-Host "   kubectl logs -n $Namespace <pod-name>" -ForegroundColor Cyan
} else {
    Write-Host "✅ All pods are running" -ForegroundColor Green
}
Write-Host ""

Write-Host "📋 Recent Events:" -ForegroundColor Cyan
Write-Host "----------------" -ForegroundColor Cyan
kubectl get events -n $Namespace --sort-by='.lastTimestamp' | Select-Object -Last 10
Write-Host ""

