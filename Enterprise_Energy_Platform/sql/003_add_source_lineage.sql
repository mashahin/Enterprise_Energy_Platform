BEGIN;

ALTER TABLE staging.meter_readings
    ADD COLUMN IF NOT EXISTS source_name TEXT;

ALTER TABLE staging.meter_readings
    ADD COLUMN IF NOT EXISTS ingestion_run_id BIGINT;

COMMENT ON COLUMN staging.meter_readings.source_name
    IS 'Physical source file or endpoint used for ingestion';

COMMENT ON COLUMN staging.meter_readings.ingestion_run_id
    IS 'Pipeline audit run ID that last inserted or updated this record';

COMMIT;