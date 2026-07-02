"""Entry point for the health device producer service.

Continuously simulates a fleet of virtual health devices and publishes their
readings to Kafka as JSON messages, keyed by device_id so that all readings
for a given device land on the same partition (and stay in order).
"""
import json
import logging
import random
import time

from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable

from common import config
from producer.simulator import build_fleet, generate_reading

logging.basicConfig(level=logging.INFO, format="%(asctime)s [producer] %(levelname)s %(message)s")
log = logging.getLogger(__name__)


def _connect_producer(retries: int = 30, delay: float = 2.0) -> KafkaProducer:
    """Connect to Kafka, retrying while the broker is still starting up."""
    for attempt in range(1, retries + 1):
        try:
            return KafkaProducer(
                bootstrap_servers=config.KAFKA_BOOTSTRAP_SERVERS,
                api_version=config.KAFKA_API_VERSION,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                key_serializer=lambda k: k.encode("utf-8") if k else None,
            )
        except NoBrokersAvailable:
            log.warning("Kafka not available yet (attempt %s/%s), retrying in %.1fs", attempt, retries, delay)
            time.sleep(delay)
    raise RuntimeError("Could not connect to Kafka after retries")


def run() -> None:
    fleet = build_fleet(config.NUM_PATIENTS)
    log.info("Simulating %d virtual devices across %d patients", len(fleet), config.NUM_PATIENTS)

    producer = _connect_producer()
    log.info("Connected to Kafka at %s, publishing to topic '%s'", config.KAFKA_BOOTSTRAP_SERVERS, config.KAFKA_TOPIC)

    try:
        while True:
            device = random.choice(fleet)
            event = generate_reading(device, config.ANOMALY_PROBABILITY)
            producer.send(config.KAFKA_TOPIC, key=event.device_id, value=event.to_dict())
            log.info("sent %s %s=%s", event.device_id, event.metric_type, event.value)
            time.sleep(config.PRODUCER_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        log.info("Shutting down producer")
    finally:
        producer.flush()
        producer.close()


if __name__ == "__main__":
    run()
