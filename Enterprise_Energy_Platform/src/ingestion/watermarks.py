
"""Watermark helpers for incremental ingestion."""
from sqlalchemy import text


def get_watermark(connection, dataset_name, source_name):
    """Return the last successful watermark, or None."""
    return connection.execute(
        text("""
            SELECT watermark_timestamp
            FROM audit.pipeline_watermarks
            WHERE dataset_name = :dataset
              AND source_name = :source
        """),
        {
            "dataset": dataset_name,
            "source": source_name
        }
    ).scalar_one_or_none()


def update_watermark(
    connection,
    dataset_name,
    source_name,
    watermark_timestamp,
    run_id
):
    """Advance the watermark without allowing it to move backwards."""
    connection.execute(
        text("""
            INSERT INTO audit.pipeline_watermarks (
                dataset_name,
                source_name,
                watermark_timestamp,
                last_successful_run_id,
                updated_at
            )
            VALUES (
                :dataset,
                :source,
                :watermark,
                :run_id,
                NOW()
            )
            ON CONFLICT (dataset_name, source_name)
            DO UPDATE SET
                watermark_timestamp = GREATEST(
                    audit.pipeline_watermarks.watermark_timestamp,
                    EXCLUDED.watermark_timestamp
                ),
                last_successful_run_id = CASE
                    WHEN EXCLUDED.watermark_timestamp >=
                         audit.pipeline_watermarks.watermark_timestamp
                    THEN EXCLUDED.last_successful_run_id
                    ELSE audit.pipeline_watermarks.last_successful_run_id
                END,
                updated_at = NOW()
        """),
        {
            "dataset": dataset_name,
            "source": source_name,
            "watermark": watermark_timestamp,
            "run_id": run_id
        }
    )

