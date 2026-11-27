# Initial lineage example

`Smart Metering Platform`
-> JSON/API extraction (`src/ingestion/rest_ingest.py` or batch fixture)
-> structural and business validation (`src/validation.py`)
-> PostgreSQL `staging.meter_readings`
-> future curated energy-consumption model
-> future reporting / analytics consumer

The audit table records dataset, source, received/accepted/rejected counts and run status. In a later iteration, add immutable run IDs to each staged row, source file/API request identifiers, transformation version and explicit column-level lineage.
