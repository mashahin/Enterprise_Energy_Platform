
import pandas as pd

from src.ingestion.loader import upsert_frame


class FakeConnection:
    """Capture SQL and parameters without requiring a database."""

    def __init__(self):
        self.statement = None
        self.parameters = None

    def execute(self, statement, parameters):
        self.statement = str(statement)
        self.parameters = parameters


def test_meter_readings_upsert_includes_lineage():
    connection = FakeConnection()

    frame = pd.DataFrame([
        {
            "meter_id": "MTR-001",
            "reading_timestamp": pd.Timestamp(
                "2026-11-24T11:45:00Z"
            ),
            "consumption_kwh": 3.25,
            "voltage_v": 120.5,
            "power_factor": 0.98,
        }
    ])

    contract = {
        "name": "meter_readings",
        "source_system": "Smart Metering Platform",
        "primary_key": ["meter_id", "reading_timestamp"],
    }

    loaded = upsert_frame(
        connection,
        frame,
        contract,
        source_name="meter_readings.xml",
        run_id=30,
    )

    assert loaded == 1
    assert '"source_name"' in connection.statement
    assert '"ingestion_run_id"' in connection.statement
    assert 'EXCLUDED."source_name"' in connection.statement
    assert 'EXCLUDED."ingestion_run_id"' in connection.statement

    row = connection.parameters[0]

    assert row["source_name"] == "meter_readings.xml"
    assert row["ingestion_run_id"] == 30
    assert row["source_system"] == "Smart Metering Platform"


def test_customers_upsert_does_not_include_meter_lineage_columns():
    connection = FakeConnection()

    frame = pd.DataFrame([
        {
            "customer_id": "C001",
            "customer_name": "Test Customer",
        }
    ])

    contract = {
        "name": "customers",
        "source_system": "Customer Information System",
        "primary_key": ["customer_id"],
    }

    loaded = upsert_frame(
        connection,
        frame,
        contract,
        source_name="customers.csv",
        run_id=31,
    )

    assert loaded == 1
    assert '"source_system"' in connection.statement
    assert '"source_name"' not in connection.statement
    assert '"ingestion_run_id"' not in connection.statement

    row = connection.parameters[0]

    assert row["source_system"] == "Customer Information System"
    assert "source_name" not in row
    assert "ingestion_run_id" not in row
