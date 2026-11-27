
-- Migration 002: Meter readings schema version 2.0
-- Adds optional electrical measurement attributes.

BEGIN;

ALTER TABLE staging.meter_readings
    ADD COLUMN IF NOT EXISTS voltage_v NUMERIC(10, 3);

ALTER TABLE staging.meter_readings
    ADD COLUMN IF NOT EXISTS power_factor NUMERIC(6, 4);

COMMENT ON COLUMN staging.meter_readings.voltage_v
    IS 'Measured electrical voltage in volts';

COMMENT ON COLUMN staging.meter_readings.power_factor
    IS 'Electrical power factor';

COMMIT;
