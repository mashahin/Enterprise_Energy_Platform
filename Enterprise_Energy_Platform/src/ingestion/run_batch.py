import json
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine
from src.config import DATABASE_URL, ROOT
from src.validation import validate_customers, validate_meter_readings
from src.audit import record_run

RAW = ROOT / "data" / "raw"
REJECTED = ROOT / "data" / "rejected"

def main():
    REJECTED.mkdir(parents=True, exist_ok=True)
    engine = create_engine(DATABASE_URL)

    customers = pd.read_csv(RAW / "customers.csv", dtype=str)
    accepted, rejected = validate_customers(customers)
    with engine.begin() as conn:
        if not accepted.empty:
            accepted.assign(source_system="Customer Information System").to_sql(
                "customers", conn, schema="staging", if_exists="append",
                index=False, method="multi"
            )
        if not rejected.empty:
            rejected.to_csv(REJECTED / "customers_rejected.csv", index=False)
        record_run(conn, "customers", "customers.csv", len(customers),
                   len(accepted), len(rejected), "SUCCESS")

    meter_rows = json.loads((RAW / "meter_readings.json").read_text(encoding="utf-8"))
    meter_df = pd.DataFrame(meter_rows)
    accepted, rejected = validate_meter_readings(meter_df)
    with engine.begin() as conn:
        if not accepted.empty:
            accepted.assign(source_system="Smart Metering Platform").to_sql(
                "meter_readings", conn, schema="staging", if_exists="append",
                index=False, method="multi"
            )
        if not rejected.empty:
            rejected.to_json(REJECTED / "meter_readings_rejected.json",
                             orient="records", indent=2, date_format="iso")
        record_run(conn, "meter_readings", "meter_readings.json",
                   len(meter_df), len(accepted), len(rejected), "SUCCESS")

    print("Batch ingestion completed. Review audit.ingestion_runs and data/rejected/.")

if __name__ == "__main__":
    main()
