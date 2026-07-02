from common.models import DeviceType
from producer.simulator import build_fleet, generate_reading


def test_build_fleet_creates_one_device_per_type_per_patient():
    fleet = build_fleet(num_patients=2)

    assert len(fleet) == 2 * len(DeviceType)
    assert {d.patient_id for d in fleet} == {"patient-001", "patient-002"}
    assert {d.device_type for d in fleet} == set(DeviceType)


def _device_of_type(fleet, device_type):
    return next(d for d in fleet if d.device_type == device_type)


def test_generate_reading_blood_pressure_has_systolic_and_diastolic():
    device = _device_of_type(build_fleet(1), DeviceType.BLOOD_PRESSURE_CUFF)
    event = generate_reading(device, anomaly_probability=0.0)

    assert set(event.value.keys()) == {"systolic", "diastolic"}
    assert 100 <= event.value["systolic"] <= 120
    assert 65 <= event.value["diastolic"] <= 80


def test_generate_reading_step_counter_is_a_small_int():
    device = _device_of_type(build_fleet(1), DeviceType.STEP_COUNTER)
    event = generate_reading(device, anomaly_probability=0.0)

    assert isinstance(event.value, int)
    assert 0 <= event.value <= 40


def test_generate_reading_normal_heart_rate_stays_in_band():
    device = _device_of_type(build_fleet(1), DeviceType.HEART_RATE_MONITOR)
    for _ in range(50):
        event = generate_reading(device, anomaly_probability=0.0)
        assert 60 <= event.value <= 100


def test_generate_reading_forced_anomaly_is_outside_normal_band():
    device = _device_of_type(build_fleet(1), DeviceType.HEART_RATE_MONITOR)
    for _ in range(50):
        event = generate_reading(device, anomaly_probability=1.0)
        assert event.value < 60 or event.value > 100
