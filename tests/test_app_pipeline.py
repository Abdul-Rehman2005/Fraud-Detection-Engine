import unittest
from unittest.mock import patch, MagicMock
import os
import json
import pandas as pd

from src.streaming.producer import start_producer
from src.streaming.processor import load_expected_features, start_processor
from src.api.main import app, load_artifacts, predict_fraud, TransactionPayLoad


class TestKafkaProducer(unittest.TestCase):

    @patch("src.streaming.producer.KafkaProducer")
    @patch("src.streaming.producer.pd.read_csv")
    @patch("src.streaming.producer.os.path.exists")
    @patch("src.streaming.producer.time.sleep")
    def test_start_producer_success(self, mock_sleep, mock_exists, mock_read_csv, mock_kafka_producer):
        mock_exists.return_value = True
        
        sample_df = pd.DataFrame([{"col1": "val1", "col2": 100}])
        mock_read_csv.return_value = sample_df

        mock_producer_instance = MagicMock()
        mock_kafka_producer.return_value = mock_producer_instance

        start_producer()

        mock_kafka_producer.assert_called_once()
        kwargs = mock_kafka_producer.call_args[1]
        value_serializer = kwargs.get("value_serializer")
        self.assertIsNotNone(value_serializer)

        test_data = {"key": "value"}
        serialized = value_serializer(test_data)
        self.assertEqual(serialized, json.dumps(test_data).encode("utf-8"))

        mock_producer_instance.send.assert_called_once_with("transactions", value={"col1": "val1", "col2": 100})
        mock_producer_instance.flush.assert_called_once()
        mock_producer_instance.close.assert_called_once()

    @patch("src.streaming.producer.os.path.exists")
    def test_start_producer_missing_file(self, mock_exists):
        mock_exists.return_value = False
        with self.assertRaises(FileNotFoundError):
            start_producer()


class TestFastAPIEndpoint(unittest.TestCase):

    def setUp(self):
        load_artifacts()

    def test_predict_fraud_payload(self):
        sample_features = {"AMT_INCOME_TOTAL": 150000.0, "AMT_CREDIT": 500000.0}
        payload = TransactionPayLoad(features=sample_features)
        result = predict_fraud(payload)
        self.assertIn("fraud_probability", result)
        self.assertIn("is_fraud", result)
        self.assertIn("risk_level", result)
        self.assertIsInstance(result["is_fraud"], bool)


class TestKafkaProcessor(unittest.TestCase):

    @patch("src.streaming.processor.requests.post")
    @patch("src.streaming.processor.redis.Redis")
    @patch("src.streaming.processor.KafkaConsumer")
    def test_start_processor_flow(self, mock_kafka_consumer, mock_redis, mock_post):
        mock_redis_instance = MagicMock()
        mock_redis.return_value = mock_redis_instance

        mock_msg = MagicMock()
        mock_msg.value = {"AMT_INCOME_TOTAL": 100000.0}
        mock_kafka_consumer.return_value = [mock_msg]

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "fraud_probability": 0.85,
            "is_fraud": True,
            "risk_level": "HIGH"
        }
        mock_post.return_value = mock_response

        start_processor()

        mock_post.assert_called_once()
        mock_redis_instance.incr.assert_any_call("global:total_transactions")
        mock_redis_instance.incr.assert_any_call("global:total_fraud_detected")
        mock_redis_instance.set.assert_called_once_with("tx:latest", json.dumps({"AMT_INCOME_TOTAL": 100000.0}))


if __name__ == "__main__":
    unittest.main()
