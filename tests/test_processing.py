from consumer.processing import classify_reading


def _event(metric_type, value):
    return {"metric_type": metric_type, "value": value}


def test_heart_rate_normal():
    assert classify_reading(_event("heart_rate", 75)) == "normal"


def test_heart_rate_warning_high():
    assert classify_reading(_event("heart_rate", 110)) == "warning"


def test_heart_rate_critical_low():
    assert classify_reading(_event("heart_rate", 40)) == "critical"


def test_spo2_warning():
    assert classify_reading(_event("spo2", 93)) == "warning"


def test_spo2_critical():
    assert classify_reading(_event("spo2", 85)) == "critical"


def test_body_temperature_critical_high():
    assert classify_reading(_event("body_temperature", 39.0)) == "critical"


def test_glucose_normal():
    assert classify_reading(_event("glucose_level", 100)) == "normal"


def test_blood_pressure_normal():
    assert classify_reading(_event("blood_pressure", {"systolic": 110, "diastolic": 70})) == "normal"


def test_blood_pressure_warning():
    assert classify_reading(_event("blood_pressure", {"systolic": 125, "diastolic": 70})) == "warning"


def test_blood_pressure_critical_from_systolic():
    assert classify_reading(_event("blood_pressure", {"systolic": 150, "diastolic": 70})) == "critical"


def test_blood_pressure_critical_from_diastolic():
    assert classify_reading(_event("blood_pressure", {"systolic": 110, "diastolic": 95})) == "critical"


def test_step_count_always_normal():
    assert classify_reading(_event("step_count", 999999)) == "normal"
