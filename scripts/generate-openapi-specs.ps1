# PowerShell script to generate OpenAPI specs from all FastAPI services
# Make sure all services are running: docker-compose up -d

Write-Host "🚀 Generating OpenAPI specs for all services..." -ForegroundColor Cyan
Write-Host ""

$services = @(
    @{Name="auth-service"; Url="http://localhost:8012"; Output="contracts/openapi/auth-service.yaml"},
    @{Name="workout-ingest-service"; Url="http://localhost:8010"; Output="contracts/openapi/workout-ingest.yaml"},
    @{Name="achievement-engine"; Url="http://localhost:8011"; Output="contracts/openapi/achievement-engine.yaml"},
    @{Name="analytics-leaderboard-service"; Url="http://localhost:8020"; Output="contracts/openapi/analytics-leaderboard-service.yaml"},
    @{Name="notification-service"; Url="http://localhost:8030"; Output="contracts/openapi/notification-service.yaml"}
)

# Ensure output directory exists
New-Item -ItemType Directory -Force -Path "contracts/openapi" | Out-Null

foreach ($service in $services) {
    Write-Host "📝 Processing $($service.Name)..." -ForegroundColor Yellow
    
    try {
        $response = Invoke-RestMethod -Uri "$($service.Url)/openapi.json" -Method Get -TimeoutSec 10 -ErrorAction Stop
        
        # Convert to YAML (requires pyyaml or use JSON)
        # For now, save as JSON - can be converted to YAML later
        $jsonContent = $response | ConvertTo-Json -Depth 10
        
        # Save to file
        $outputPath = $service.Output
        $outputPath | Split-Path -Parent | ForEach-Object { New-Item -ItemType Directory -Force -Path $_ | Out-Null }
        $jsonContent | Out-File -FilePath $outputPath -Encoding UTF8
        
        Write-Host "✅ $($service.Name): Spec saved to $($service.Output)" -ForegroundColor Green
    }
    catch {
        Write-Host "❌ $($service.Name): Failed to fetch OpenAPI spec - $_" -ForegroundColor Red
    }
    
    Write-Host ""
}

Write-Host "✨ OpenAPI spec generation complete!" -ForegroundColor Cyan
Write-Host ""
Write-Host "💡 Tip: Make sure all services are running before generating specs:" -ForegroundColor Yellow
Write-Host "   docker-compose up -d" -ForegroundColor Yellow

