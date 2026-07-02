"""Generates realistic (and occasionally anomalous) mock health device readings."""
import random
from dataclasses import dataclass
from typing import List

from common.models import DeviceType, HealthEvent


@dataclass
class VirtualDevice:
    device_id: str
    device_type: DeviceType
    patient_id: str


def build_fleet(num_patients: int) -> List[VirtualDevice]:
    """Create one virtual device of each type for every simulated patient."""
    devices = []
    for i in range(num_patients):
        patient_id = f"patient-{i + 1:03d}"
        for device_type in DeviceType:
            device_id = f"{device_type.value}-{patient_id}"
            devices.append(VirtualDevice(device_id, device_type, patient_id))
    return devices


# (normal_low, normal_high, plausible_floor, plausible_ceiling) per scalar metric device.
_NORMAL_RANGES = {
    DeviceType.HEART_RATE_MONITOR: (60, 100, 30, 180),
    DeviceType.PULSE_OXIMETER: (95, 100, 70, 100),
    DeviceType.THERMOMETER: (36.1, 37.2, 33.0, 41.0),
    DeviceType.GLUCOSE_MONITOR: (70, 140, 30, 400),
}


def _random_in(lo: float, hi: float, ndigits: int = 1) -> float:
    return round(random.uniform(lo, hi), ndigits)


def generate_reading(device: VirtualDevice, anomaly_probability: float) -> HealthEvent:
    """Produce one plausible reading for the given device.

    With probability `anomaly_probability` the reading is pushed outside its
    normal band, so the consumer's severity classifier has something to flag.
    """
    is_anomaly = random.random() < anomaly_probability
    device_type = device.device_type

    if device_type == DeviceType.BLOOD_PRESSURE_CUFF:
        if is_anomaly:
            value = {"systolic": _random_in(150, 190, 0), "diastolic": _random_in(95, 110, 0)}
        else:
            value = {"systolic": _random_in(100, 120, 0), "diastolic": _random_in(65, 80, 0)}

    elif device_type == DeviceType.STEP_COUNTER:
        # Steps taken since the last report; there is no "anomalous" step count.
        value = random.randint(0, 40)

    else:
        normal_lo, normal_hi, floor, ceiling = _NORMAL_RANGES[device_type]
        if is_anomaly:
            value = _random_in(floor, normal_lo) if random.random() < 0.5 else _random_in(normal_hi, ceiling)
        else:
            value = _random_in(normal_lo, normal_hi)

    return HealthEvent.create(
        patient_id=device.patient_id,
        device_id=device.device_id,
        device_type=device_type,
        value=value,
    )
