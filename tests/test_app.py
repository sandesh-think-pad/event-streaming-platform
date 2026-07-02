import pytest

from consumer.app import create_app
from consumer.store import HealthDataStore


@pytest.fixture
def client():
    store = HealthDataStore()
    store.record({
        "device_id": "heart_rate_monitor-patient-001",
        "patient_id": "patient-001",
        "device_type": "heart_rate_monitor",
        "metric_type": "heart_rate",
        "value": 72,
        "unit": "bpm",
        "timestamp": 1700000000.0,
        "severity": "normal",
    })
    app = create_app(store)
    app.testing = True
    return app.test_client()


def test_index_renders(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Health Device" in resp.data


def test_latest_endpoint_returns_seeded_reading(client):
    resp = client.get("/api/latest")
    data = resp.get_json()

    assert resp.status_code == 200
    assert len(data) == 1
    assert data[0]["device_id"] == "heart_rate_monitor-patient-001"


def test_events_endpoint_returns_seeded_event(client):
    resp = client.get("/api/events")
    assert len(resp.get_json()) == 1


def test_stats_endpoint(client):
    stats = client.get("/api/stats").get_json()
    assert stats["total_events"] == 1
    assert stats["normal"] == 1


def test_healthz(client):
    assert client.get("/healthz").get_json() == {"status": "ok"}
