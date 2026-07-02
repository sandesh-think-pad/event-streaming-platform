"""Shared data model for events flowing from health devices through Kafka."""
from __future__ import annotations

import enum
import time
import uuid
from dataclasses import dataclass
from typing import Any


class DeviceType(str, enum.Enum):
    HEART_RATE_MONITOR = "heart_rate_monitor"
    PULSE_OXIMETER = "pulse_oximeter"
    THERMOMETER = "thermometer"
    BLOOD_PRESSURE_CUFF = "blood_pressure_cuff"
    GLUCOSE_MONITOR = "glucose_monitor"
    STEP_COUNTER = "step_counter"


class MetricType(str, enum.Enum):
    HEART_RATE = "heart_rate"
    SPO2 = "spo2"
    BODY_TEMPERATURE = "body_temperature"
    BLOOD_PRESSURE = "blood_pressure"
    GLUCOSE_LEVEL = "glucose_level"
    STEP_COUNT = "step_count"


# Maps each device to the metric it reports and its default unit.
DEVICE_METRIC_MAP = {
    DeviceType.HEART_RATE_MONITOR: (MetricType.HEART_RATE, "bpm"),
    DeviceType.PULSE_OXIMETER: (MetricType.SPO2, "%"),
    DeviceType.THERMOMETER: (MetricType.BODY_TEMPERATURE, "C"),
    DeviceType.BLOOD_PRESSURE_CUFF: (MetricType.BLOOD_PRESSURE, "mmHg"),
    DeviceType.GLUCOSE_MONITOR: (MetricType.GLUCOSE_LEVEL, "mg/dL"),
    DeviceType.STEP_COUNTER: (MetricType.STEP_COUNT, "steps"),
}


@dataclass
class HealthEvent:
    event_id: str
    patient_id: str
    device_id: str
    device_type: str
    metric_type: str
    value: Any  # float for most metrics, {"systolic": .., "diastolic": ..} for blood pressure
    unit: str
    timestamp: float

    @classmethod
    def create(
        cls,
        patient_id: str,
        device_id: str,
        device_type: DeviceType,
        value: Any,
        unit: str | None = None,
    ) -> "HealthEvent":
        metric_type, default_unit = DEVICE_METRIC_MAP[device_type]
        return cls(
            event_id=str(uuid.uuid4()),
            patient_id=patient_id,
            device_id=device_id,
            device_type=device_type.value,
            metric_type=metric_type.value,
            value=value,
            unit=unit or default_unit,
            timestamp=time.time(),
        )

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "patient_id": self.patient_id,
            "device_id": self.device_id,
            "device_type": self.device_type,
            "metric_type": self.metric_type,
            "value": self.value,
            "unit": self.unit,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "HealthEvent":
        return cls(**data)
