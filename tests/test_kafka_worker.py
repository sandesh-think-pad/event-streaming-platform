from unittest.mock import patch

from consumer.kafka_worker import ConsumerWorker
from consumer.store import HealthDataStore


class FakeMessage:
    def __init__(self, value):
        self.value = value


def test_run_classifies_and_records_incoming_messages():
    store = HealthDataStore()
    worker = ConsumerWorker(store)

    fake_event = {
        "event_id": "1",
        "patient_id": "patient-001",
        "device_id": "hr-1",
        "device_type": "heart_rate_monitor",
        "metric_type": "heart_rate",
        "value": 150,
        "unit": "bpm",
        "timestamp": 1700000000.0,
    }

    # `_connect` normally returns a KafkaConsumer, which `run` iterates over
    # forever. A plain list is iterable too, and exhausts after one message,
    # so `run` returns naturally without needing a live broker or a thread.
    with patch.object(worker, "_connect", return_value=[FakeMessage(fake_event)]):
        worker.run()

    latest = store.latest_readings()
    assert len(latest) == 1
    assert latest[0]["severity"] == "critical"
    assert latest[0]["device_id"] == "hr-1"
