"""Business logic for evaluating incoming health device readings.

This is the "processing" step of the pipeline: raw readings are classified
into a severity (normal / warning / critical) using clinically-inspired
threshold bands before being handed to the dashboard.
"""
from common.models import MetricType

SEVERITY_NORMAL = "normal"
SEVERITY_WARNING = "warning"
SEVERITY_CRITICAL = "critical"
_SEVERITY_ORDER = [SEVERITY_NORMAL, SEVERITY_WARNING, SEVERITY_CRITICAL]

# Scalar metric thresholds: breach of the "warning" bound is a warning,
# breach of the "critical" bound is critical. Bounds are inclusive.
THRESHOLDS = {
    MetricType.HEART_RATE.value: {
        "critical_low": 50, "warning_low": 60, "warning_high": 100, "critical_high": 130,
    },
    MetricType.SPO2.value: {
        "critical_low": 90, "warning_low": 95,
    },
    MetricType.BODY_TEMPERATURE.value: {
        "critical_low": 35.5, "warning_low": 36.1, "warning_high": 37.2, "critical_high": 38.0,
    },
    MetricType.GLUCOSE_LEVEL.value: {
        "critical_low": 60, "warning_low": 70, "warning_high": 140, "critical_high": 180,
    },
}


def _classify_scalar(metric_type: str, value: float) -> str:
    bounds = THRESHOLDS.get(metric_type)
    if not bounds:
        return SEVERITY_NORMAL
    if ("critical_low" in bounds and value <= bounds["critical_low"]) or (
        "critical_high" in bounds and value >= bounds["critical_high"]
    ):
        return SEVERITY_CRITICAL
    if ("warning_low" in bounds and value <= bounds["warning_low"]) or (
        "warning_high" in bounds and value >= bounds["warning_high"]
    ):
        return SEVERITY_WARNING
    return SEVERITY_NORMAL


def _classify_blood_pressure(value: dict) -> str:
    systolic, diastolic = value["systolic"], value["diastolic"]

    if systolic >= 140 or systolic < 90 or diastolic >= 90 or diastolic < 60:
        systolic_severity = SEVERITY_CRITICAL if (systolic >= 140 or systolic < 90) else SEVERITY_NORMAL
        diastolic_severity = SEVERITY_CRITICAL if (diastolic >= 90 or diastolic < 60) else SEVERITY_NORMAL
    else:
        systolic_severity = SEVERITY_WARNING if systolic >= 120 else SEVERITY_NORMAL
        diastolic_severity = SEVERITY_WARNING if diastolic >= 80 else SEVERITY_NORMAL

    return max(systolic_severity, diastolic_severity, key=_SEVERITY_ORDER.index)


def classify_reading(event: dict) -> str:
    """Return one of 'normal', 'warning', 'critical' for a health event dict."""
    metric_type = event["metric_type"]
    value = event["value"]

    if metric_type == MetricType.BLOOD_PRESSURE.value:
        return _classify_blood_pressure(value)
    if metric_type == MetricType.STEP_COUNT.value:
        return SEVERITY_NORMAL
    return _classify_scalar(metric_type, value)
