CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS audit;

CREATE TABLE IF NOT EXISTS staging.customers (
    customer_id TEXT NOT NULL,
    account_id TEXT NOT NULL,
    service_location TEXT,
    source_system TEXT NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (customer_id, account_id)
);

CREATE TABLE IF NOT EXISTS staging.meter_readings (
    meter_id TEXT NOT NULL,
    reading_timestamp TIMESTAMPTZ NOT NULL,
    consumption_kwh NUMERIC(14, 4) NOT NULL CHECK (consumption_kwh >= 0),
    source_system TEXT NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (meter_id, reading_timestamp)
);

CREATE TABLE IF NOT EXISTS staging.assets (
    asset_id TEXT PRIMARY KEY,
    asset_type TEXT NOT NULL,
    facility TEXT NOT NULL,
    source_system TEXT NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS staging.weather_observations (
    station_id TEXT NOT NULL,
    observed_at TIMESTAMPTZ NOT NULL,
    temperature_c NUMERIC(8, 3),
    precipitation_mm NUMERIC(10, 3),
    source_system TEXT NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (station_id, observed_at)
);

CREATE TABLE IF NOT EXISTS audit.ingestion_runs (
    run_id BIGSERIAL PRIMARY KEY,
    dataset_name TEXT NOT NULL,
    source_name TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ,
    records_received INTEGER NOT NULL DEFAULT 0,
    records_accepted INTEGER NOT NULL DEFAULT 0,
    records_rejected INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    details TEXT
);
