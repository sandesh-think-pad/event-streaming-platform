from common.models import DeviceType, HealthEvent, MetricType


def test_create_sets_expected_fields():
    event = HealthEvent.create("patient-001", "hr-1", DeviceType.HEART_RATE_MONITOR, 72)

    assert event.patient_id == "patient-001"
    assert event.device_id == "hr-1"
    assert event.device_type == DeviceType.HEART_RATE_MONITOR.value
    assert event.metric_type == MetricType.HEART_RATE.value
    assert event.unit == "bpm"
    assert event.value == 72
    assert event.event_id
    assert event.timestamp > 0


def test_create_allows_unit_override():
    event = HealthEvent.create("patient-001", "temp-1", DeviceType.THERMOMETER, 98.6, unit="F")
    assert event.unit == "F"


def test_to_dict_and_from_dict_roundtrip():
    event = HealthEvent.create("patient-002", "temp-1", DeviceType.THERMOMETER, 36.9)
    data = event.to_dict()

    assert data["device_type"] == "thermometer"
    assert HealthEvent.from_dict(data) == event
