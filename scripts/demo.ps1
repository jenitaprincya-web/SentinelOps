$ErrorActionPreference = "Stop"

Write-Host "=== DEMO 1: Starting Sentinel Ops Docker Compose Stack ===" -ForegroundColor Cyan
if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }
docker compose up -d --build

Write-Host "Waiting for core health checks..."
Start-Sleep -Seconds 20
docker compose ps

Write-Host "`n=== DEMO 2: Sending Telemetry to Sentinel Gateway ===" -ForegroundColor Cyan
$telemetry = Get-Content "tests/payloads/sample_telemetry_anomaly.json" -Raw
Invoke-RestMethod -Method Post -Uri "http://localhost:8082/api/v1/telemetry" -ContentType "application/json" -Body $telemetry | ConvertTo-Json -Depth 5

Write-Host "`n=== DEMO 3: Simulating Monitoring Alert Webhook ===" -ForegroundColor Cyan
$alert = Get-Content "tests/payloads/sample_alert_webhook.json" -Raw
Invoke-RestMethod -Method Post -Uri "http://localhost:8082/api/v1/webhooks/alerts" -ContentType "application/json" -Body $alert | ConvertTo-Json -Depth 5

Write-Host "`n=== DEMO 4 & 5: Sending CI Failure Log to AI Triage (with Secret Redaction) ===" -ForegroundColor Cyan
$ci = Get-Content "tests/payloads/sample_ci_failure.json" -Raw
Invoke-RestMethod -Method Post -Uri "http://localhost:8090/api/v1/triage/ci" -ContentType "application/json" -Body $ci | ConvertTo-Json -Depth 5

Write-Host "`n=== DEMO 6: Prometheus Live Scrape Targets ===" -ForegroundColor Cyan
$targets = Invoke-RestMethod -Uri "http://localhost:9092/api/v1/targets"
$targets.data.activeTargets | Select-Object @{N='Job';E={$_.labels.job}}, health, scrapeUrl | Format-Table -AutoSize

Write-Host "`n=== DEMO 7: Grafana Dashboards ===" -ForegroundColor Cyan
Write-Host "Open Grafana: http://localhost:3002 (admin / sentinel_grafana_local)"
Write-Host "Open Prometheus: http://localhost:9092"
Write-Host "Open Alertmanager: http://localhost:9093"
