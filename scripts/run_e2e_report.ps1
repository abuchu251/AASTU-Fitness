param(
  [string]$BaseUrl = "http://localhost",
  [int]$Iterations = 10,
  [int]$PropagationTimeoutS = 25,
  [int]$Retries = 2,
  [double]$RetryBackoffS = 0.5
)

$ErrorActionPreference = "Stop"

Write-Host "== Installing E2E test dependencies ==" -ForegroundColor Cyan
python -m pip install -r tests/e2e/requirements.txt

Write-Host "== Running E2E performance + resilience report ==" -ForegroundColor Cyan
python tests/e2e/perf_report.py `
  --base-url $BaseUrl `
  --iterations $Iterations `
  --propagation-timeout-s $PropagationTimeoutS `
  --retries $Retries `
  --retry-backoff-s $RetryBackoffS `
  --out-md tests/e2e/perf_report.md `
  --out-csv tests/e2e/perf_report.csv

Write-Host "== Report generated ==" -ForegroundColor Green
Write-Host "Markdown: tests/e2e/perf_report.md" -ForegroundColor Green
Write-Host "CSV:      tests/e2e/perf_report.csv" -ForegroundColor Green
