# Enterprise Energy Data Platform
## Phase 1: Governance foundations and data integration

This starter project is designed for local Windows development with PostgreSQL and a new Conda environment. Microsoft Purview is deliberately deferred until the local datasets, metadata and pipelines exist.

### Architecture
Source files / REST APIs -> Python ingestion -> validation -> PostgreSQL staging tables -> curated tables.
Governance artifacts (inventory, glossary, YAML metadata, classification policy) document ownership, meaning, structure and controls.

### 1. Prerequisites
- Miniconda or Anaconda
- PostgreSQL 15+ (local installation)
- Git (recommended)

### 2. Create the Python environment
From Anaconda Prompt, in this project directory:
```bash
conda env create -f environment.yml
conda activate enterprise-energy
```
If you prefer pip after activating a clean Python 3.11 environment:
```bash
pip install -r requirements.txt
```

### 3. Create PostgreSQL database and user
Open pgAdmin or psql as a PostgreSQL administrator and run:
```sql
CREATE USER energy_user WITH PASSWORD 'change_me';
CREATE DATABASE energy_platform OWNER energy_user;
```
Use a strong local password and update `.env`. Do not commit `.env` to Git.

Copy `.env.example` to `.env` and adjust `DATABASE_URL` if your host, port, database or credentials differ.

### 4. Create schema and load sample data
```bash
python -m src.setup_db
python -m src.ingestion.run_batch
```
The sample ingestion loads the provided synthetic CSV and JSON fixtures. It validates required fields and basic business rules, writes accepted records to PostgreSQL staging tables, and writes rejected records to `data/rejected/`.

### 5. Test
```bash
pytest -q
```

### 6. Run the generic REST connector
Set `SOURCE_API_URL` to an endpoint that returns a JSON array or an object containing a `results` array:
```powershell
$env:SOURCE_API_URL="https://your-approved-api.example/v1/readings"
python -m src.ingestion.rest_ingest
```
The connector supports optional `SOURCE_API_TOKEN` bearer authentication. Use only APIs you are authorized to access. The example endpoint is intentionally not hard-coded.

### Project layout
- `governance/`: inventory, glossary, classification and dataset contracts
- `data/raw/`: synthetic source fixtures
- `data/rejected/`: rejected records from validation
- `src/`: database setup, validation, ingestion and audit logging
- `sql/`: PostgreSQL DDL
- `tests/`: automated validation tests

### Governance and security notes
- The sample data is synthetic and contains no real customer information.
- Treat customer/account data as confidential in a real utility environment.
- Keep credentials in environment variables or a secrets manager, never source code.
- This starter demonstrates lightweight governance metadata and lineage logging. It is not a substitute for enterprise catalog, access governance, retention, privacy or regulatory controls.
- Purview integration is a later module, after source registration and metadata contracts are stable.


## Milestone 3 — Metadata-driven ingestion

The reusable pipeline reads dataset contracts from `governance/metadata/*.yaml`.
It supports CSV, JSON, XML and REST JSON extraction, validates fields against the
contract, writes rejected rows to `data/rejected/`, and upserts accepted records
into PostgreSQL staging tables using each contract's declared primary key.

Run from the project root with the `enterprise-energy` Conda environment active:

```bash
python -m src.ingestion.pipeline
pytest -q
```

Check the XML reader independently:

```bash
python -c "from src.ingestion.readers import read_xml; print(read_xml('data/raw/weather_sample.xml', 'observation'))"
```

To add a dataset, create a YAML contract with `dataset.name`, `source_system`,
`fields` (name/type/nullable), and `primary_key`, then call
`run_pipeline(contract_path, source)` from `src.ingestion.pipeline`.
Supported source types are `csv`, `json`, `xml`, and `rest`. For REST, use only
authorized endpoints and place bearer tokens in environment variables.

PostgreSQL tables must exist and match the contract columns. Upserts are idempotent
for the declared primary key. This is a portfolio implementation; pagination,
streaming, schema evolution, secrets-vault integration, dead-letter queues and
formal lineage capture remain future enhancements.
