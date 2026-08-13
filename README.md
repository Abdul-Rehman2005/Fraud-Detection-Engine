# Real-Time Fraud Detection Engine

## Overview

The Real-Time Fraud Detection Engine is an end-to-end machine learning system designed to detect high-risk financial transactions in real time. The project combines an offline model training pipeline with an online streaming architecture.

### System Architecture

The runtime system consists of four primary components:

1. **Apache Kafka (Event Streaming)**: Serves as the high-throughput message broker ingestion layer for streaming transaction payloads.
2. **FastAPI (Inference Service)**: Exposes a low-latency REST endpoint (POST /predict) that preprocesses raw transaction payloads, applies feature scaling, and generates fraud probability scores using a trained XGBoost model.
3. **Stream Processor (Scoring Worker)**: A Python worker that consumes messages from Kafka, submits feature vectors to the FastAPI endpoint, and writes live metrics into Redis.
4. **Redis & Streamlit (Cache & Monitoring)**: Redis caches aggregated global statistics (total transactions, fraud count) and the latest transaction payload. Streamlit renders a live monitoring dashboard refreshed at 1-second intervals.

`
[Streaming CSV] ---> [Kafka Producer] ---> [Kafka Topic: transactions]
                                                   |
                                                   v
[Streamlit UI] <--- [Redis Cache] <--- [Stream Processor Worker]
                                                   |
                                                   v
                                        [FastAPI Scoring Endpoint]
                                                   |
                                                   v
                                         [XGBoost Classifier]
`

---

## Dataset Attribution

This project utilizes the Home Credit Default Risk dataset sourced from Kaggle:
- **Dataset Source**: https://www.kaggle.com/datasets/mishra5001/credit-card
- **Data Owner / Creator**: Home Credit Group & Kaggle

**Notice of Non-Ownership**: The author of this repository does not claim credit, copyright, or ownership of this dataset. The dataset is used strictly for non-commercial educational and portfolio demonstration purposes. All credit belongs to the original dataset authors and Home Credit Group.

---

## Model Explanation

### XGBoost Overview

Extreme Gradient Boosting (XGBoost) is an optimized distributed gradient boosting library based on gradient-boosted decision trees (GBDT). Unlike traditional decision trees or random forests that train trees independently, gradient boosting builds trees sequentially. Each new tree fits to the residual errors (gradients) left uncorrected by the ensemble of previous trees.

### Why XGBoost Suits Tabular Data and Imbalance

1. **Handling Tabular Heterogeneity**: Tabular datasets contain mixed continuous, discrete, and categorical feature scales. Decision-tree-based algorithms are scale-invariant, eliminating the need for strict normality assumptions.
2. **Gradient and Hessian Optimization**: XGBoost optimizes a second-order Taylor expansion of the loss function, allowing precise step size determination even in skewed loss landscapes.
3. **Imbalance Adjustment**: The dataset exhibits extreme class imbalance (less than 8% positive fraud labels). XGBoost provides native loss weight tuning (scale_pos_weight) and integrates effectively with synthetic oversampling techniques like SMOTE.

---

## Model Selection Process

During the initial experimental and exploratory phase, multiple model families were evaluated:
- **Logistic Regression**: Evaluated as a linear baseline; proved insufficient due to complex non-linear feature interactions.
- **Random Forest**: Provided improved non-linear capacity but exhibited higher memory consumption and slower latency compared to gradient boosting.
- **LightGBM**: Delivered fast training iteration speeds and competitive performance.
- **XGBoost**: Selected as the final production model due to superior generalization performance, stable handling of sparse categorical encodings, and robust artifact serialization support.

To preserve clarity, conciseness, and maintainability in the final repository deliverable, only the finalized XGBoost pipeline implementation is retained in the training notebooks (
otebooks/model_training_with_previous_applications.ipynb).

---

## Project Structure

`
fraud-detection-engine/
├── .env                       # Environment configuration file (gitignored)
├── .gitignore                 # Version control exclusion rules
├── Makefile                   # Build and orchestration targets
├── docker-compose.yml         # Container configuration for Kafka, Zookeeper, and Redis
├── requirements.txt           # Python dependency manifest
├── README.md                  # System documentation
├── data/                      # Raw and streaming pool CSV files (gitignored)
├── models_artifact/           # Serialized model, scaler parameters, and metrics JSON
│   ├── metrics.json
│   ├── scaler_params.json
│   └── xgboost_fraud_v1.json
├── notebooks/                 # Model training and data exploration notebooks
│   └── model_training_with_previous_applications.ipynb
├── scripts/                   # System start/stop PowerShell orchestration scripts
│   ├── start_all.ps1
│   └── stop_all.ps1
├── src/                       # Application source code
│   ├── api/
│   │   └── main.py            # FastAPI scoring service endpoint
│   ├── dashboard/
│   │   └── app.py             # Streamlit monitoring dashboard
│   ├── features/              # Feature engineering utilities
│   ├── models/                # Model wrappers
│   └── streaming/
│       ├── processor.py       # Kafka consumer and Redis caching worker
│       └── producer.py        # Kafka event producer stream
└── tests/                     # Unit and integration test suite
    └── test_app_pipeline.py
`

---

## Environment Setup and Installation

### 1. Prerequisites
- Python 3.12+
- Docker Desktop (with Docker Compose enabled)
- Git

### 2. Create Virtual Environment

`ash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# Linux / macOS:
source venv/bin/activate
`

### 3. Install Dependencies

`ash
pip install --upgrade pip
pip install -r requirements.txt
`

### 4. Configure Environment Variables

Create a .env file in the root directory (or use the pre-configured defaults):

`ini
KAFKA_TOPIC=transactions
KAFKA_SERVER=localhost:9092
REDIS_HOST=localhost
REDIS_PORT=6379
API_HOST=127.0.0.1
API_PORT=8000
API_URL=http://127.0.0.1:8000/predict
MODEL_FILENAME=xgboost_fraud_v1.json
SCALER_FILENAME=scaler_params.json
STREAMING_CSV_FILENAME=streaming_pool.csv
`

---

## Running the System

### Option A: Using PowerShell Orchestration Script (Recommended on Windows)

Start all containers and services in auto-launched terminal windows:

`powershell
.\scripts\start_all.ps1
`

To stop all services cleanly:

`powershell
.\scripts\stop_all.ps1
`

### Option B: Using Makefile

Start infrastructure containers:

`ash
make infra-up
`

Run components individually in separate terminal sessions:

`ash
# Terminal 1: FastAPI API
make api

# Terminal 2: Stream Processor
make processor

# Terminal 3: Streamlit Dashboard
make dashboard

# Terminal 4: Event Producer
make producer
`

Tear down infrastructure containers:

`ash
make infra-down
`

### Option C: Manual Commands

`ash
# 1. Start Docker containers
docker-compose up -d

# 2. Start FastAPI scoring service
python -m uvicorn src.api.main:app --reload --port 8000

# 3. Start stream processor
python src/streaming/processor.py

# 4. Start Streamlit dashboard
python -m streamlit run src/dashboard/app.py

# 5. Start event producer
python src/streaming/producer.py
`

---

## Verification and Testing

Run the automated test suite to verify pipeline functionality:

`ash
python -m pytest
`

---

## Model Metrics and Known Limitations

### Documented Performance Metrics

The finalized model artifact (xgboost_fraud_v1.json) evaluated on the test partition yields:
- **ROC-AUC**: ~0.7307
- **PR-AUC**: ~0.2122

### Analytical Finding on Performance Limits

The observed metrics reflect the structural characteristics of loan application data at the primary table level (pplication_data.csv). Incorporating secondary relational tables (such as aggregated metrics from previous_application.csv) yielded marginal performance improvements (+0.01 ROC-AUC gain). 

This finding is documented as an inherent property of static application-level financial risk modeling, where behavioural transaction logs or real-time feature streams provide higher predictive signal than application metadata alone.
