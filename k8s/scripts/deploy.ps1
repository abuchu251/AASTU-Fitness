# Kubernetes Deployment Script for PowerShell
# Usage: .\deploy.ps1 [namespace]

param(
    [string]$Namespace = "fitness-platform"
)

$ErrorActionPreference = "Stop"

Write-Host "🚀 Deploying Fitness Platform to Kubernetes..." -ForegroundColor Cyan
Write-Host "Namespace: $Namespace" -ForegroundColor Yellow
Write-Host ""

# Check if kubectl is available
try {
    $null = kubectl version --client 2>&1
} catch {
    Write-Host "❌ kubectl is not installed or not in PATH" -ForegroundColor Red
    exit 1
}

# Check if cluster is accessible
try {
    $null = kubectl cluster-info 2>&1
    Write-Host "✅ Kubernetes cluster is accessible" -ForegroundColor Green
} catch {
    Write-Host "❌ Cannot connect to Kubernetes cluster" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please start a Kubernetes cluster first:" -ForegroundColor Yellow
    Write-Host "  - minikube start" -ForegroundColor Cyan
    Write-Host "  - Or enable Kubernetes in Docker Desktop" -ForegroundColor Cyan
    exit 1
}

Write-Host ""

$K8sDir = Join-Path $PSScriptRoot ".."

# Step 1: Create namespace
Write-Host "📦 Step 1: Creating namespace..." -ForegroundColor Cyan
kubectl apply -f (Join-Path $K8sDir "namespace.yaml")
Start-Sleep -Seconds 2
Write-Host "✅ Namespace created" -ForegroundColor Green
Write-Host ""

# Step 2: Create secrets
Write-Host "🔐 Step 2: Creating secrets..." -ForegroundColor Cyan
Write-Host "⚠️  WARNING: Make sure to update secrets/app-secrets.yaml with production values!" -ForegroundColor Yellow
$response = Read-Host "Continue with secrets deployment? (y/n)"
if ($response -eq "y" -or $response -eq "Y") {
    kubectl apply -f (Join-Path $K8sDir "secrets\app-secrets.yaml")
    Write-Host "✅ Secrets created" -ForegroundColor Green
} else {
    Write-Host "⏭️  Skipping secrets (you can deploy them manually later)" -ForegroundColor Yellow
}
Write-Host ""

# Step 3: Create configmaps
Write-Host "⚙️  Step 3: Creating configmaps..." -ForegroundColor Cyan
kubectl apply -f (Join-Path $K8sDir "configmaps\")
Write-Host "✅ ConfigMaps created" -ForegroundColor Green
Write-Host ""

# Step 4: Deploy databases
Write-Host "🗄️  Step 4: Deploying databases..." -ForegroundColor Cyan
kubectl apply -f (Join-Path $K8sDir "databases\")
Write-Host "⏳ Waiting for databases to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 10
Write-Host "✅ Databases deployed" -ForegroundColor Green
Write-Host ""

# Step 5: Deploy infrastructure
Write-Host "🔧 Step 5: Deploying infrastructure (RabbitMQ, Redis)..." -ForegroundColor Cyan
kubectl apply -f (Join-Path $K8sDir "infrastructure\")
Write-Host "⏳ Waiting for RabbitMQ to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 10
Write-Host "✅ Infrastructure deployed" -ForegroundColor Green
Write-Host ""

# Step 6: Deploy backend services
Write-Host "🚀 Step 6: Deploying backend services..." -ForegroundColor Cyan
kubectl apply -f (Join-Path $K8sDir "services\")
Write-Host "⏳ Waiting for services to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 10
Write-Host "✅ Backend services deployed" -ForegroundColor Green
Write-Host ""

# Step 7: Deploy frontend
Write-Host "🎨 Step 7: Deploying frontend..." -ForegroundColor Cyan
kubectl apply -f (Join-Path $K8sDir "frontend\")
Write-Host "✅ Frontend deployed" -ForegroundColor Green
Write-Host ""

# Step 8: Deploy ingress
Write-Host "🌐 Step 8: Deploying ingress..." -ForegroundColor Cyan
kubectl apply -f (Join-Path $K8sDir "ingress\")
Write-Host "✅ Ingress deployed" -ForegroundColor Green
Write-Host ""

# Summary
Write-Host "📊 Deployment Summary" -ForegroundColor Cyan
Write-Host "====================" -ForegroundColor Cyan
kubectl get pods -n $Namespace
Write-Host ""
kubectl get svc -n $Namespace
Write-Host ""
kubectl get ingress -n $Namespace
Write-Host ""

Write-Host "✅ Deployment complete!" -ForegroundColor Green
Write-Host ""
Write-Host "📝 Next steps:" -ForegroundColor Yellow
Write-Host "1. Check pod status: kubectl get pods -n $Namespace" -ForegroundColor Cyan
Write-Host "2. View logs: kubectl logs -n $Namespace deployment/<service-name>" -ForegroundColor Cyan
Write-Host "3. Port forward for testing:" -ForegroundColor Cyan
Write-Host "   - Frontend: kubectl port-forward -n $Namespace svc/frontend 3000:80" -ForegroundColor Cyan
Write-Host "   - RabbitMQ UI: kubectl port-forward -n $Namespace svc/rabbitmq-management 15672:15672" -ForegroundColor Cyan
Write-Host "4. Access RabbitMQ Management: http://localhost:15672 (admin/admin)" -ForegroundColor Cyan
Write-Host ""

