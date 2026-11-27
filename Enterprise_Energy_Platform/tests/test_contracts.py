import pandas as pd
import pytest
from src.ingestion.contracts import validate_frame

def test_contract_validation_splits_valid_and_invalid_meter_rows():
    contract = {
        "name": "meter_readings",
        "fields": [
            {"name": "meter_id", "type": "string", "nullable": False},
            {"name": "reading_timestamp", "type": "timestamp", "nullable": False},
            {"name": "consumption_kwh", "type": "decimal", "nullable": False},
        ],
    }
    frame = pd.DataFrame([
        {"meter_id": " M-1 ", "reading_timestamp": "2026-01-01T00:00:00Z", "consumption_kwh": "12.5"},
        {"meter_id": "M-2", "reading_timestamp": "not-a-date", "consumption_kwh": "5"},
        {"meter_id": "M-3", "reading_timestamp": "2026-01-01T00:15:00Z", "consumption_kwh": "-1"},
    ])
    accepted, rejected = validate_frame(frame, contract)
    assert len(accepted) == 1
    assert accepted.iloc[0]["meter_id"] == "M-1"
    assert len(rejected) == 2
    assert "rejection_reason" in rejected.columns

def test_missing_contract_column_fails_fast():
    contract = {"name": "x", "fields": [{"name": "id", "type": "string", "nullable": False}]}
    with pytest.raises(ValueError, match="missing required columns"):
        validate_frame(pd.DataFrame({"other": ["x"]}), contract)
