# PowerShell script to seed test data
# This submits sample workouts which will trigger achievements, leaderboard updates, and notifications

Write-Host "🌱 Seeding test data..." -ForegroundColor Green
Write-Host ""

$workouts = @(
    @{userId="user-123"; type="running"; duration=45; distance=8.5; calories=600},
    @{userId="user-123"; type="cycling"; duration=60; distance=25.0; calories=500},
    @{userId="user-456"; type="swimming"; duration=30; distance=1.0; calories=300},
    @{userId="user-789"; type="running"; duration=40; distance=6.0; calories=450},
    @{userId="user-789"; type="weightlifting"; duration=45; distance=0; calories=350}
)

$count = 0
foreach ($workout in $workouts) {
    $count++
    Write-Host "[$count/$($workouts.Count)] Submitting workout for $($workout.userId)..." -ForegroundColor Cyan
    
    try {
        $body = $workout | ConvertTo-Json
        $response = Invoke-RestMethod -Uri "http://localhost:8010/workouts/submit" -Method Post -ContentType "application/json" -Body $body
        Write-Host "  ✓ Workout submitted: $($response.workoutId)" -ForegroundColor Green
    } catch {
        Write-Host "  ✗ Failed: $_" -ForegroundColor Red
    }
    
    Start-Sleep -Seconds 1
}

Write-Host ""
Write-Host "✅ Seeded $count workouts!" -ForegroundColor Green
Write-Host ""
Write-Host "⏳ Waiting 5 seconds for event processing..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

Write-Host ""
Write-Host "📊 Check the results:" -ForegroundColor Cyan
Write-Host "  - Frontend: http://localhost:3000" -ForegroundColor White
Write-Host "  - Leaderboard: http://localhost:3000/leaderboard" -ForegroundColor White
Write-Host "  - Achievements: http://localhost:3000/achievements" -ForegroundColor White
Write-Host "  - Notifications: http://localhost:3000/notifications" -ForegroundColor White