"""PostgreSQL upsert and ingestion-run audit helpers."""
from __future__ import annotations
import pandas as pd
import json
from sqlalchemy import text

def upsert_frame(connection, frame, contract: dict, target_schema: str = "staging") -> int:
    if frame.empty:
        return 0
    dataset = contract["name"]
    allowed = {"customers", "meter_readings", "assets", "weather"}
    if dataset not in allowed:
        raise ValueError(f"Dataset '{dataset}' is not enabled for PostgreSQL loading.")
    table = "weather_observations" if dataset == "weather" else dataset
    columns = list(frame.columns)
    pk = contract.get("primary_key", [])
    if not pk or not set(pk).issubset(columns):
        raise ValueError(f"{dataset}: primary_key must be declared and present in the frame.")
    # Identifiers are sourced from controlled YAML contracts, then strictly validated.
    import re
    identifiers = [target_schema, table, *columns, *pk]
    if any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", item) for item in identifiers):
        raise ValueError("Unsafe SQL identifier in dataset contract.")
    update_cols = [c for c in columns if c not in pk]
    placeholders = ", ".join(f":{c}" for c in columns)
    col_sql = ", ".join(f'"{c}"' for c in columns)
    if update_cols:
        update_sql = ", ".join(f'"{c}" = EXCLUDED."{c}"' for c in update_cols)
        conflict_sql = f"DO UPDATE SET {update_sql}, ingested_at = now()"
    else:
        conflict_sql = "DO NOTHING"
    sql = text(
        f'INSERT INTO "{target_schema}"."{table}" ({col_sql}, "source_system") '
        f'VALUES ({placeholders}, :source_system) '
        f'ON CONFLICT ({", ".join(f""" "{c}" """ for c in pk)}) {conflict_sql}'
    )
    source_system = contract.get("source_system", "Unspecified source")
    rows = frame.to_dict(orient="records")
    for row in rows:
        row["source_system"] = source_system
        # pandas timestamps and nullable scalars are converted to Python-native values.
        for key, value in list(row.items()):
            if pd.isna(value):
                row[key] = None
            elif hasattr(value, "to_pydatetime"):
                row[key] = value.to_pydatetime()
            elif hasattr(value, "item"):
                row[key] = value.item()
    connection.execute(sql, rows)
    return len(rows)

def start_run(connection, dataset: str, source: str) -> int:
    return connection.execute(text("""
        INSERT INTO audit.ingestion_runs
          (dataset_name, source_name, status, details)
        VALUES (:dataset, :source, 'RUNNING', 'Metadata-driven ingestion')
        RETURNING run_id
    """), {"dataset": dataset, "source": source}).scalar_one()

def finish_run(connection, run_id: int, received: int, accepted: int,
               rejected: int, status: str, details: str = "") -> None:
    connection.execute(text("""
        UPDATE audit.ingestion_runs
        SET completed_at = now(), records_received = :received,
            records_accepted = :accepted, records_rejected = :rejected,
            status = :status, details = :details
        WHERE run_id = :run_id
    """), {"run_id": run_id, "received": received, "accepted": accepted,
           "rejected": rejected, "status": status, "details": details})
