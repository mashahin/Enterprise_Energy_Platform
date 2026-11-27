
"""Metadata-driven ingestion with incremental watermark support."""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

from src.config import DATABASE_URL, ROOT
from src.ingestion.contracts import load_contract, validate_frame
from src.ingestion.loader import upsert_frame, start_run, finish_run
from src.ingestion.readers import (
    read_csv,
    read_json,
    read_xml,
    read_rest_json,
)
from src.ingestion.watermarks import (
    get_watermark,
    update_watermark,
)

METADATA = ROOT / "governance" / "metadata"
REJECTED = ROOT / "data" / "rejected"

OVERLAP_MINUTES = 15


def extract(source: dict) -> pd.DataFrame:
    """Read data from the configured source."""
    kind = source["type"].lower()

    if kind == "csv":
        return read_csv(ROOT / source["path"])

    if kind == "json":
        return read_json(ROOT / source["path"])

    if kind == "xml":
        return read_xml(ROOT / source["path"], source["record_tag"])

    if kind == "rest":
        token = os.getenv(source.get("token_env", "")) or None
        return read_rest_json(source["url"], token=token)

    raise ValueError(f"Unsupported source type: {kind}")


def filter_incremental(
    accepted: pd.DataFrame,
    rejected: pd.DataFrame,
    watermark,
) -> tuple[pd.DataFrame, pd.DataFrame, object]:
    """
    Apply a 15-minute lookback to accepted and rejected records.

    Rejected records with invalid timestamps are retained for investigation.
    """
    if watermark is None:
        return accepted, rejected, None

    boundary = watermark - pd.Timedelta(minutes=OVERLAP_MINUTES)

    accepted = accepted.copy()
    rejected = rejected.copy()

    accepted["reading_timestamp"] = pd.to_datetime(
        accepted["reading_timestamp"],
        errors="coerce",
        utc=True,
    )

    accepted = accepted.loc[
        accepted["reading_timestamp"] >= boundary
    ].copy()

    if not rejected.empty:
        rejected_timestamps = pd.to_datetime(
            rejected["reading_timestamp"],
            errors="coerce",
            utc=True,
        )

        # Keep recent rejected records and records whose timestamp
        # cannot be parsed. Invalid timestamps cannot be safely filtered.
        rejected_mask = (
            rejected_timestamps.isna()
            | (rejected_timestamps >= boundary)
        )

        rejected = rejected.loc[rejected_mask].copy()

    return accepted, rejected, boundary


def get_source_name(source: dict) -> str:
    """Resolve a stable source identifier for audit and watermark records."""
    return source.get(
        "name",
        source.get("path", source.get("url", "source"))
    )


def run_pipeline(
    contract_path: str | Path,
    source: dict,
    engine=None,
) -> dict:
    """Run one metadata-driven ingestion job."""
    contract = load_contract(contract_path)
    dataset = contract["name"]
    source_name = get_source_name(source)

    db_engine = engine or create_engine(DATABASE_URL)

    # Commit the RUNNING audit record independently. This allows a
    # subsequent FAILED status to survive a rollback of the load transaction.
    with db_engine.begin() as conn:
        run_id = start_run(conn, dataset, source_name)

    received = 0
    accepted_count = 0
    rejected_count = 0

    try:
        # Extract and validate.
        frame = extract(source)
        received = len(frame)

        accepted, rejected = validate_frame(frame, contract)

        watermark = None
        boundary = None
        new_watermark = None

        # Incremental processing currently applies to meter readings.
        if dataset == "meter_readings":
            with db_engine.connect() as conn:
                watermark = get_watermark(
                    conn,
                    dataset,
                    source_name,
                )

            accepted, rejected, boundary = filter_incremental(
                accepted,
                rejected,
                watermark,
            )

            # Derive the new watermark from all parseable source timestamps.
            # Rejected records are safe to include because they are retained
            # in the quarantine file below.
            if "reading_timestamp" in frame.columns:
                parsed_timestamps = pd.to_datetime(
                    frame["reading_timestamp"],
                    errors="coerce",
                    utc=True,
                )

                new_watermark = parsed_timestamps.max()

                if pd.isna(new_watermark):
                    new_watermark = None

        accepted_count = len(accepted)
        rejected_count = len(rejected)

        REJECTED.mkdir(parents=True, exist_ok=True)

        # Retain rejected records by run rather than overwriting the
        # previous run's rejection file.
        if not rejected.empty:
            rejection_path = (
                REJECTED / f"{dataset}_run_{run_id}_rejected.json"
            )

            rejected.to_json(
                rejection_path,
                orient="records",
                indent=2,
                date_format="iso",
            )

        # Load accepted data and advance the watermark atomically.
        with db_engine.begin() as conn:
            loaded = upsert_frame(
                conn,
                accepted,
                contract,
                source_name=source_name,
                run_id=run_id,
            )

            if (
                dataset == "meter_readings"
                and new_watermark is not None
            ):
                update_watermark(
                    conn,
                    dataset,
                    source_name,
                    new_watermark,
                    run_id,
                )

            details = (
                f"Rows submitted to upsert: {loaded}; "
                f"overlap_minutes: {OVERLAP_MINUTES}; "
                f"watermark_before: {watermark}; "
                f"overlap_boundary: {boundary}; "
                f"watermark_candidate: {new_watermark}"
            )

            finish_run(
                conn,
                run_id,
                received,
                accepted_count,
                rejected_count,
                "SUCCESS",
                details,
            )

        return {
            "dataset": dataset,
            "received": received,
            "accepted": accepted_count,
            "rejected": rejected_count,
            "loaded": loaded,
            "run_id": run_id,
            "watermark": str(new_watermark) if new_watermark is not None else None,
        }

    except Exception as exc:
        # The load transaction has rolled back. Record failure separately.
        with db_engine.begin() as conn:
            finish_run(
                conn,
                run_id,
                received,
                accepted_count,
                rejected_count,
                "FAILED",
                str(exc)[:2000],
            )

        raise


def main():
    jobs = [
        (
            "customers.yaml",
            {
                "type": "csv",
                "path": "data/raw/customers.csv",
                "name": "customers.csv",
            },
        ),
        (
            "meter_readings.yaml",
            {
                "type": "json",
                "path": "data/raw/meter_readings.json",
                "name": "meter_readings.json",
            },
        ),
        (
            "meter_readings.yaml",
            {
                "type": "xml",
                "path": "data/raw/meter_readings.xml",
                "record_tag": "meter_reading",
                "name": "meter_readings.xml",
            },
        ),
        (
            "meter_readings.yaml",
            {
                "type": "rest",
                "url": "http://127.0.0.1:8000/api/v1/meter-readings",
                "name": "smart_meter_rest_api",
            },
        ),
    ]

    for contract_file, source in jobs:
        result = run_pipeline(METADATA / contract_file, source)
        print(result)


if __name__ == "__main__":
    main()
