# Fraud Detection Engine — Clean Shutdown Script

Write-Host "========================================================" -ForegroundColor Red
Write-Host " Stopping Fraud Detection Engine System Pipeline" -ForegroundColor Red
Write-Host "========================================================" -ForegroundColor Red

 = Split-Path -Parent 

Write-Host "
Stopping Docker Containers..." -ForegroundColor Yellow
docker-compose -f "\docker-compose.yml" down

Write-Host "
Teardown complete!" -ForegroundColor Green
