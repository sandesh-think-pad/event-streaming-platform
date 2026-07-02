"""Thread-safe in-memory store for the latest readings and recent event log.

The Kafka consumer thread writes to this store; Flask request handlers read
from it. A single lock is enough here since the store is small and reads/
writes are brief.
"""
import threading
from collections import deque
from typing import Deque, Dict, List

DEFAULT_MAX_EVENT_LOG = 200


class HealthDataStore:
    def __init__(self, max_log: int = DEFAULT_MAX_EVENT_LOG):
        self._lock = threading.Lock()
        self._latest: Dict[str, dict] = {}
        self._log: Deque[dict] = deque(maxlen=max_log)
        self._counts = {"normal": 0, "warning": 0, "critical": 0}

    def record(self, enriched_event: dict) -> None:
        """Store an event that has already been classified (has a 'severity' key)."""
        with self._lock:
            self._latest[enriched_event["device_id"]] = enriched_event
            self._log.appendleft(enriched_event)
            self._counts[enriched_event["severity"]] += 1

    def latest_readings(self) -> List[dict]:
        with self._lock:
            return sorted(self._latest.values(), key=lambda e: (e["patient_id"], e["device_type"]))

    def recent_events(self, limit: int = 50) -> List[dict]:
        with self._lock:
            return list(self._log)[:limit]

    def stats(self) -> dict:
        with self._lock:
            return {
                "total_events": sum(self._counts.values()),
                "devices": len(self._latest),
                **self._counts,
            }
