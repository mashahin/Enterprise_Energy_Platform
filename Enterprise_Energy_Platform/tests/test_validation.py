import pandas as pd
from src.validation import validate_customers, validate_meter_readings

def test_customer_validation_rejects_missing_id():
    df = pd.DataFrame([
        {"customer_id": "C1", "account_id": "A1"},
        {"customer_id": "", "account_id": "A2"},
    ])
    accepted, rejected = validate_customers(df)
    assert len(accepted) == 1
    assert len(rejected) == 1

def test_meter_validation_rejects_negative_and_bad_timestamp():
    df = pd.DataFrame([
        {"meter_id": "M1", "reading_timestamp": "2026-01-01T00:00:00Z", "consumption_kwh": 1.2},
        {"meter_id": "M2", "reading_timestamp": "bad-date", "consumption_kwh": 1.0},
        {"meter_id": "M3", "reading_timestamp": "2026-01-01T00:15:00Z", "consumption_kwh": -1},
    ])
    accepted, rejected = validate_meter_readings(df)
    assert len(accepted) == 1
    assert len(rejected) == 2
