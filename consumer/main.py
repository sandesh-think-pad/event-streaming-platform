"""Entry point for the consumer + dashboard service."""
import logging

from common import config
from consumer.app import create_app
from consumer.kafka_worker import ConsumerWorker
from consumer.store import HealthDataStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s [consumer] %(levelname)s %(message)s")

store = HealthDataStore()
app = create_app(store)


def main() -> None:
    worker = ConsumerWorker(store)
    worker.start()
    app.run(host="0.0.0.0", port=config.FLASK_PORT, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
