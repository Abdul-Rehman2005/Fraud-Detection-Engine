# Fraud Detection Engine — Windows One-Click Starter Script

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host " Starting Fraud Detection Engine System Pipeline" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan

 = Split-Path -Parent 

# 1. Start Docker Containers
Write-Host "
[1/5] Starting Docker Containers (Kafka, Zookeeper, Redis)..." -ForegroundColor Yellow
docker-compose -f "\docker-compose.yml" up -d

Write-Host "Waiting 12 seconds for Kafka and Redis services to initialize..." -ForegroundColor DarkGray
Start-Sleep -Seconds 12

# 2. Start FastAPI Server
Write-Host "
[2/5] Starting FastAPI Scoring Service..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd ''; .\venv\Scripts\python.exe -m uvicorn src.api.main:app --reload --port 8000"

Start-Sleep -Seconds 3

# 3. Start Kafka Processor
Write-Host "
[3/5] Starting Kafka Consumer / Scoring Processor..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd ''; .\venv\Scripts\python.exe src/streaming/processor.py"

Start-Sleep -Seconds 2

# 4. Start Streamlit Dashboard
Write-Host "
[4/5] Starting Streamlit Real-Time Dashboard..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd ''; .\venv\Scripts\python.exe -m streamlit run src/dashboard/app.py"

Start-Sleep -Seconds 3

# 5. Start Kafka Producer
Write-Host "
[5/5] Starting Kafka Transaction Producer..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd ''; .\venv\Scripts\python.exe src/streaming/producer.py"

Write-Host "
========================================================" -ForegroundColor Green
Write-Host " System started successfully!" -ForegroundColor Green
Write-Host " Dashboard: http://localhost:8501" -ForegroundColor Green
Write-Host " FastAPI API: http://127.0.0.1:8000/docs" -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Green
