from consumer.store import HealthDataStore


def _event(device_id, patient_id="p1", severity="normal", timestamp=1):
    return {
        "device_id": device_id,
        "patient_id": patient_id,
        "device_type": "thermometer",
        "severity": severity,
        "timestamp": timestamp,
    }


def test_record_replaces_latest_reading_for_same_device():
    store = HealthDataStore()
    store.record(_event("d1", severity="normal", timestamp=1))
    store.record(_event("d1", severity="warning", timestamp=2))

    latest = store.latest_readings()
    assert len(latest) == 1
    assert latest[0]["severity"] == "warning"


def test_recent_events_orders_newest_first():
    store = HealthDataStore()
    store.record(_event("d1", timestamp=1))
    store.record(_event("d2", timestamp=2))

    events = store.recent_events()
    assert [e["device_id"] for e in events] == ["d2", "d1"]


def test_recent_events_respects_max_log_size():
    store = HealthDataStore(max_log=3)
    for i in range(5):
        store.record(_event(f"d{i}", timestamp=i))

    assert len(store.recent_events(limit=10)) == 3


def test_stats_counts_by_severity():
    store = HealthDataStore()
    store.record(_event("d1", severity="critical"))
    store.record(_event("d2", severity="normal"))

    stats = store.stats()
    assert stats == {"total_events": 2, "devices": 2, "normal": 1, "warning": 0, "critical": 1}
