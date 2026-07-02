from unittest.mock import MagicMock, patch

from kafka.errors import NoBrokersAvailable

from producer.main import _connect_producer


def test_connect_producer_retries_until_broker_is_available():
    calls = {"count": 0}

    def side_effect(*args, **kwargs):
        calls["count"] += 1
        if calls["count"] < 3:
            raise NoBrokersAvailable()
        return MagicMock()

    with patch("producer.main.KafkaProducer", side_effect=side_effect), \
         patch("producer.main.time.sleep") as mock_sleep:
        producer = _connect_producer(retries=5, delay=0)

    assert calls["count"] == 3
    assert producer is not None
    assert mock_sleep.call_count == 2


def test_connect_producer_raises_after_exhausting_retries():
    with patch("producer.main.KafkaProducer", side_effect=NoBrokersAvailable()), \
         patch("producer.main.time.sleep"):
        try:
            _connect_producer(retries=3, delay=0)
            assert False, "expected RuntimeError"
        except RuntimeError:
            pass
