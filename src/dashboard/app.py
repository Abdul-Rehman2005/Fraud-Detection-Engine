import os
import time
import json
import redis
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

st.set_page_config(
    page_title="Fraud Engine Dashboard",
    page_icon="🛡️",
    layout="wide"
)


# Connect to Redis
@st.cache_resource
def get_redis_client():
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0, decode_responses=True)

st.title("🛡️ Streaming Fraud Detection Engine")
st.markdown("Real-time operational monitoring powered by Kafka, FastAPI, and XGBoost.")

placeholder = st.empty()

while True:
    try:
        r = get_redis_client()
        total_txs = int(r.get("global:total_transactions") or 0)
        total_fraud = int(r.get("global:total_fraud_detected") or 0)
        
        fraud_rate = (total_fraud / total_txs * 100) if total_txs > 0 else 0.0

        with placeholder.container():
            # Top-level KPI metrics
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Transactions Processed", f"{total_txs:,}")
            col2.metric("Fraudulent Transactions Detected", f"{total_fraud:,}", delta_color="inverse")
            col3.metric("Current Fraud Rate", f"{fraud_rate:.2f}%")

            st.divider()

            # Latest raw feature payload stored in Redis
            latest_tx_raw = r.get("tx:latest")
            if latest_tx_raw:
                st.subheader("⚡ Latest Streaming Payload")
                latest_tx = json.loads(latest_tx_raw)
                
                st.json(latest_tx)
            else:
                st.info("Waiting for incoming transaction stream from Kafka...")

    except redis.exceptions.ConnectionError:
        with placeholder.container():
            st.error("⚠️ Connection Error: Unable to connect to Redis server at localhost:6379. Make sure Redis is running via Docker Compose.")

    time.sleep(1)  # Refresh dashboard UI every second
