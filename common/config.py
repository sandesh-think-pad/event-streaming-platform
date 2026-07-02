"""Centralized environment-driven configuration shared by producer and consumer."""
import os


def _tuple_env(name: str, default: str) -> tuple:
    return tuple(int(x) for x in os.environ.get(name, default).split(","))


KAFKA_BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPIC = os.environ.get("KAFKA_TOPIC", "health-device-events")
KAFKA_CONSUMER_GROUP = os.environ.get("KAFKA_CONSUMER_GROUP", "health-dashboard")

# Pinning the protocol version sidesteps a known kafka-python hang/incompatibility
# when it auto-probes API versions against modern (3.x) Kafka brokers.
KAFKA_API_VERSION = _tuple_env("KAFKA_API_VERSION", "2,5,0")

NUM_PATIENTS = int(os.environ.get("NUM_PATIENTS", "5"))
PRODUCER_INTERVAL_SECONDS = float(os.environ.get("PRODUCER_INTERVAL_SECONDS", "1.5"))
ANOMALY_PROBABILITY = float(os.environ.get("ANOMALY_PROBABILITY", "0.08"))

FLASK_PORT = int(os.environ.get("FLASK_PORT", "5000"))
