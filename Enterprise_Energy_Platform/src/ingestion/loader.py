"""PostgreSQL upsert and ingestion-run audit helpers."""
from __future__ import annotations
import pandas as pd
import json
import re
from sqlalchemy import text


def upsert_frame(
    connection,
    frame,
    contract: dict,
    source_name: str,
    run_id: int,
    target_schema: str = "staging",
) -> int:
    """Upsert records and retain the latest ingestion lineage."""
    if frame.empty:
        return 0

    dataset = contract["name"]
    allowed = {"customers", "meter_readings", "assets", "weather"}

    if dataset not in allowed:
        raise ValueError(
            f"Dataset '{dataset}' is not enabled for PostgreSQL loading."
        )

    table = "weather_observations" if dataset == "weather" else dataset

    columns = list(frame.columns)
    pk = contract.get("primary_key", [])

    if not pk or not set(pk).issubset(columns):
        raise ValueError(
            f"{dataset}: primary_key must be declared and present in the frame."
        )

    # These columns are managed by the ingestion framework.
    managed_columns = ["source_system"]

    if dataset == "meter_readings":
        managed_columns.extend([
            "source_name",
            "ingestion_run_id",
        ])

    # Validate all SQL identifiers before constructing the statement.
    
    identifiers = [
        target_schema, table, *columns, *pk, *managed_columns,
        "ingested_at",
    ]

    if any(
        not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", item)
        for item in identifiers
    ):
        raise ValueError("Unsafe SQL identifier in dataset contract.")

    insert_columns = columns + managed_columns

    placeholders = ", ".join(f":{c}" for c in insert_columns)
    col_sql = ", ".join(f'"{c}"' for c in insert_columns)

    update_columns = [
        c for c in insert_columns if c not in pk
    ]

    if update_columns:
        update_sql = ", ".join(
            f'"{c}" = EXCLUDED."{c}"'
            for c in update_columns
        )
        conflict_sql = f"DO UPDATE SET {update_sql}, ingested_at = now()"
    else:
        conflict_sql = "DO NOTHING"

    pk_sql = ", ".join(f'"{c}"' for c in pk)

    sql = text(
        f'INSERT INTO "{target_schema}"."{table}" ({col_sql}) '
        f'VALUES ({placeholders}) '
        f'ON CONFLICT ({pk_sql}) {conflict_sql}'
    )

    source_system = contract.get(
        "source_system",
        "Unspecified source",
    )

    rows = frame.to_dict(orient="records")

    for row in rows:
        row["source_system"] = source_system
        if dataset == "meter_readings":
            row["source_name"] = source_name
            row["ingestion_run_id"] = run_id

        # Convert pandas values to Python-native values for PostgreSQL.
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
