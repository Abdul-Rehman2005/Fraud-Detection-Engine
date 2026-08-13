# =============================================================================
# Fraud Detection Engine — Makefile
# Usage:
#   make infra-up     Start Kafka + Redis via Docker Compose
#   make api          Start the FastAPI scoring service
#   make processor    Start the Kafka consumer / scoring processor
#   make producer     Start the Kafka transaction producer
#   make dashboard    Launch the Streamlit monitoring dashboard
#   make test         Run the full pytest suite
#   make infra-down   Tear down Docker containers
#
# Prerequisites:
#   - Docker Desktop must be running
#   - Activate the virtual environment before calling any Python targets:
#       Windows:  .\venv\Scripts\activate
#       Unix:     source venv/bin/activate
# =============================================================================

PYTHON := python
VENV_PYTHON := .\venv\Scripts\python.exe

.PHONY: infra-up infra-down api processor producer dashboard test run

## Start Kafka (+ Zookeeper) and Redis containers in the background
infra-up:
	docker-compose up -d
	@echo "Waiting 15 seconds for Kafka to be ready..."
	ping -n 16 127.0.0.1 > nul

## Stop and remove all Docker containers defined in docker-compose.yml
infra-down:
	docker-compose down

## Start the FastAPI scoring service (uvicorn, auto-reload enabled)
api:
	$(VENV_PYTHON) -m uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000

## Start the Kafka consumer + Redis caching processor
processor:
	$(VENV_PYTHON) src/streaming/processor.py

## Start the Kafka transaction producer (streams CSV rows at 1 tx/sec)
producer:
	$(VENV_PYTHON) src/streaming/producer.py

## Launch the Streamlit real-time monitoring dashboard
dashboard:
	$(VENV_PYTHON) -m streamlit run src/dashboard/app.py

## Run the full pytest test suite
test:
	$(VENV_PYTHON) -m pytest -v

## Start everything in sequence (infrastructure first, then services)
## Note: each service will block the terminal. Use start_all.ps1 instead
## for opening each component in its own window automatically.
run: infra-up
	@echo "Infrastructure ready. Start remaining services manually or use scripts/start_all.ps1"
