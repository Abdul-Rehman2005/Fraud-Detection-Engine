import os
import json
import time
import pandas as pd
from kafka import KafkaProducer
from dotenv import load_dotenv

load_dotenv()

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))  # src/streaming
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, "..", ".."))  # fraud-detection-engine

KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "transactions")
KAFKA_SERVER = os.getenv("KAFKA_SERVER", "localhost:9092")
CSV_FILENAME = os.getenv("STREAMING_CSV_FILENAME", "streaming_pool.csv")
CSV_PATH = os.path.join(PROJECT_ROOT, "data", CSV_FILENAME)



def start_producer():
    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(f"File not found at: {CSV_PATH}")

    producer = None
    try:
        producer = KafkaProducer(
            bootstrap_servers=KAFKA_SERVER,
            value_serializer=lambda x: json.dumps(x).encode("utf-8")
        )
        print(f"Loading sample streaming data from: {CSV_PATH}")
        df = pd.read_csv(CSV_PATH)

        print("Press Ctrl+C to exit")
        for idx, row in df.iterrows():
            transaction = row.to_dict()
            producer.send(KAFKA_TOPIC, value=transaction)
            time.sleep(1)
    except KeyboardInterrupt:
        print("Streaming of data has been stopped")
    finally:
        if producer is not None:
            producer.flush()
            producer.close()


if __name__ == "__main__":
    start_producer()