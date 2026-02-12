# Setup Kubernetes Cluster Script
# This script helps set up a local Kubernetes cluster

Write-Host "Kubernetes Cluster Setup" -ForegroundColor Cyan
Write-Host "===========================" -ForegroundColor Cyan
Write-Host ""

# Check if minikube is installed
$minikubeInstalled = $false
try {
    $null = minikube version 2>&1
    $minikubeInstalled = $true
} catch {
    $minikubeInstalled = $false
}

# Check if Docker Desktop Kubernetes is available
$dockerDesktopK8s = $false
try {
    $contexts = docker context ls --format "{{.Name}}"
    if ($contexts -match "desktop") {
        $dockerDesktopK8s = $true
    }
} catch {
    $dockerDesktopK8s = $false
}

Write-Host "Available Options:" -ForegroundColor Yellow
Write-Host ""

if ($minikubeInstalled) {
    Write-Host "Option 1: Minikube (Recommended for local development)" -ForegroundColor Green
    Write-Host "   Command: minikube start" -ForegroundColor Cyan
    Write-Host ""
}

if ($dockerDesktopK8s) {
    Write-Host "Option 2: Docker Desktop Kubernetes" -ForegroundColor Green
    Write-Host "   Steps:" -ForegroundColor Cyan
    Write-Host "   1. Open Docker Desktop" -ForegroundColor White
    Write-Host "   2. Go to Settings > Kubernetes" -ForegroundColor White
    Write-Host "   3. Enable Kubernetes" -ForegroundColor White
    Write-Host "   4. Click Apply & Restart" -ForegroundColor White
    Write-Host ""
}

if (-not $minikubeInstalled -and -not $dockerDesktopK8s) {
    Write-Host "No Kubernetes cluster found" -ForegroundColor Red
    Write-Host ""
    Write-Host "Installation Options:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Option 1: Install Minikube" -ForegroundColor Cyan
    Write-Host "  Download from: https://minikube.sigs.k8s.io/docs/start/" -ForegroundColor White
    Write-Host "  Or use Chocolatey: choco install minikube" -ForegroundColor White
    Write-Host ""
    Write-Host "Option 2: Use Docker Desktop" -ForegroundColor Cyan
    Write-Host "  Enable Kubernetes in Docker Desktop settings" -ForegroundColor White
    Write-Host ""
    Write-Host "Option 3: Use kind (Kubernetes in Docker)" -ForegroundColor Cyan
    Write-Host "  Install: choco install kind" -ForegroundColor White
    Write-Host "  Create cluster: kind create cluster" -ForegroundColor White
    Write-Host ""
    exit 1
}

# Ask user which option to use
Write-Host "Which option would you like to use?" -ForegroundColor Yellow
if ($minikubeInstalled) {
    Write-Host "1. Minikube" -ForegroundColor Cyan
}
if ($dockerDesktopK8s) {
    Write-Host "2. Docker Desktop Kubernetes" -ForegroundColor Cyan
}
$choice = Read-Host "Enter choice"

if ($choice -eq "1" -and $minikubeInstalled) {
    Write-Host ""
    Write-Host "Starting Minikube..." -ForegroundColor Cyan
    minikube start
    Write-Host ""
    Write-Host "Minikube started!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next: Set Docker to use Minikube's Docker daemon:" -ForegroundColor Yellow
    Write-Host "   minikube docker-env | Invoke-Expression" -ForegroundColor Cyan
    Write-Host ""
} elseif ($choice -eq "2" -and $dockerDesktopK8s) {
    Write-Host ""
    Write-Host "Please enable Kubernetes in Docker Desktop:" -ForegroundColor Yellow
    Write-Host "   1. Open Docker Desktop" -ForegroundColor White
    Write-Host "   2. Go to Settings > Kubernetes" -ForegroundColor White
    Write-Host "   3. Check Enable Kubernetes" -ForegroundColor White
    Write-Host "   4. Click Apply & Restart" -ForegroundColor White
    Write-Host "   5. Wait for Kubernetes to start" -ForegroundColor White
    Write-Host ""
    Write-Host "Then run: kubectl cluster-info" -ForegroundColor Cyan
    Write-Host ""
} else {
    Write-Host "Invalid choice" -ForegroundColor Red
    exit 1
}
