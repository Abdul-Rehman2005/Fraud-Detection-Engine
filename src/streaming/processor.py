import os
import json
import redis
import requests
from kafka import KafkaConsumer
from dotenv import load_dotenv

load_dotenv()

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, "..", ".."))

SCALER_FILENAME = os.getenv("SCALER_FILENAME", "scaler_params.json")
SCALER_PATH = os.path.join(PROJECT_ROOT, "models_artifact", SCALER_FILENAME)

KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "transactions")
KAFKA_SERVER = os.getenv("KAFKA_SERVER", "localhost:9092")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/predict")



def load_expected_features():
    if os.path.exists(SCALER_PATH):
        with open(SCALER_PATH, "r") as f:
            scaler_params = json.load(f)
            return scaler_params.get("feature_names", [])
    return []


def start_processor():
    expected_features = load_expected_features()
    try:
        r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0, decode_responses=True)
        r.ping()
        print("Connected to Redis cache.")
    except Exception as e:
        print(f"Warning: Could not connect to Redis at {REDIS_HOST}:{REDIS_PORT}: {e}")
        r = None

    consumer = None
    try:
        consumer = KafkaConsumer(
            KAFKA_TOPIC,
            bootstrap_servers=KAFKA_SERVER,
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            auto_offset_reset="latest",
            group_id="fraud-processor-group"
        )
        print(f"Processor listening on topic '{KAFKA_TOPIC}'...\n")

        for message in consumer:
            transaction = message.value
            
            feature_vector = {col: transaction.get(col, 0.0) for col in expected_features} if expected_features else transaction
            
            try:
                response = requests.post(API_URL, json={"features": feature_vector}, timeout=2)
                result = response.json()
                
                if r is not None:
                    # Cache prediction outcome in Redis
                    r.incr("global:total_transactions")
                    if result.get("is_fraud"):
                        r.incr("global:total_fraud_detected")
                    
                    # Store latest transaction payload for Streamlit dashboard
                    r.set("tx:latest", json.dumps(transaction))
                    
                print(f"Tx Processed | Risk: {result.get('risk_level')} | Prob: {result.get('fraud_probability')}")
                
            except requests.exceptions.RequestException as e:
                print(f"API call failed: {e}")

    except KeyboardInterrupt:
        print("\nProcessor stopped by user.")
    finally:
        if consumer is not None and hasattr(consumer, "close"):
            consumer.close()


if __name__ == "__main__":
    start_processor()