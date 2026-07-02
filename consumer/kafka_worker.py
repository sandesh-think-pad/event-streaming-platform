"""Background Kafka consumer thread that classifies and stores incoming events."""
import json
import logging
import threading
import time

from kafka import KafkaConsumer
from kafka.errors import NoBrokersAvailable

from common import config
from consumer.processing import classify_reading
from consumer.store import HealthDataStore

log = logging.getLogger(__name__)


class ConsumerWorker(threading.Thread):
    """Consumes health-device events from Kafka and feeds a HealthDataStore."""

    def __init__(self, store: HealthDataStore):
        super().__init__(daemon=True, name="kafka-consumer-worker")
        self.store = store

    def _connect(self, retries: int = 30, delay: float = 2.0) -> KafkaConsumer:
        for attempt in range(1, retries + 1):
            try:
                return KafkaConsumer(
                    config.KAFKA_TOPIC,
                    bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
                    api_version=config.KAFKA_API_VERSION,
                    group_id=config.KAFKA_CONSUMER_GROUP,
                    value_deserializer=lambda v: json.loads(v.decode("utf-8")),
                    key_deserializer=lambda k: k.decode("utf-8") if k else None,
                    auto_offset_reset="latest",
                    enable_auto_commit=True,
                )
            except NoBrokersAvailable:
                log.warning("Kafka not available yet (attempt %s/%s)", attempt, retries)
                time.sleep(delay)
        raise RuntimeError("Could not connect to Kafka after retries")

    def run(self) -> None:
        consumer = self._connect()
        log.info("Consumer connected, listening on topic '%s'", config.KAFKA_TOPIC)
        for message in consumer:
            event = message.value
            severity = classify_reading(event)
            self.store.record({**event, "severity": severity})
