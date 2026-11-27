
from sqlalchemy import create_engine, text
from src.config import DATABASE_URL
from src.ingestion.watermarks import (
    get_watermark,
    update_watermark
)

engine = create_engine(DATABASE_URL)

with engine.begin() as connection:

    dataset = "meter_readings"
    source = "meter_readings.json"

    # Initially, no watermark should exist.
    current = get_watermark(
        connection, dataset, source
    )

    print("Initial watermark:", current)

    # Insert a sample watermark.
    sample_timestamp = "2026-01-01T12:00:00Z"

    run_id = connection.execute(
        text("""
            SELECT run_id
            FROM audit.ingestion_runs
            WHERE dataset_name = :dataset
              AND status = 'SUCCESS'
            ORDER BY run_id DESC
            LIMIT 1
        """),
        {"dataset": dataset}
    ).scalar_one()

    update_watermark(
        connection,
        dataset,
        source,
        sample_timestamp,
        run_id
    )

    # Read it back.
    updated = get_watermark(
        connection, dataset, source
    )

    print("Updated watermark:", updated)
    print("Associated run ID:", run_id)
