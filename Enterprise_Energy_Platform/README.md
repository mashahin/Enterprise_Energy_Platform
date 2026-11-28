# Enterprise Energy Data Platform

**A Python and PostgreSQL portfolio project demonstrating multi-source energy data integration, data quality, incremental ingestion, schema evolution, and data traceability.**

[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-blue)](https://www.postgresql.org/)
[![Status](https://img.shields.io/badge/Stage%201-Completed-success)](#project-status)

## 1. Project overview

The Enterprise Energy Data Platform is an independent portfolio project that explores how heterogeneous energy-sector data can be integrated into a consistent, auditable data environment.

Energy organizations work with data from multiple operational and business sources, including customer records, smart meters, asset systems, weather services, and external APIs. These sources differ in format, structure, quality, and update frequency.

This project addresses the integration challenge by developing a reusable, metadata-driven Python ingestion framework backed by PostgreSQL.

The implementation currently focuses on **Stage 1: Data Integration Foundations**. It establishes a working ingestion framework that extracts data from multiple source formats, validates records against YAML-based contracts, loads accepted records into PostgreSQL, quarantines rejected records, and maintains ingestion audit information.

The project uses synthetic energy-sector data. It is not connected to Manitoba Hydro's production systems and does not represent its internal architecture or technology stack.

## 2. Project objectives

The longer-term objective is to develop an extensible energy data platform that demonstrates:

- Integration of heterogeneous data sources.
- Consistent data validation and quality controls.
- Metadata-driven ingestion and processing.
- Reliable database loading and incremental updates.
- Data traceability and auditability.
- Data transformation and preparation for analytics.
- Data governance and metadata management.
- Scalable processing and automation.

The implementation is being developed incrementally, with each stage building on the preceding one.

## 3. Current project status

**Stage 1 is completed.** The current implementation includes a reusable multi-source ingestion framework, PostgreSQL staging tables, data validation, incremental loading, schema compatibility checks, audit logging, and record-level lineage for meter readings.

| Capability | Status |
|---|---|
| CSV ingestion | Implemented |
| JSON ingestion | Implemented |
| XML ingestion | Implemented |
| REST JSON ingestion | Implemented using a local simulated API |
| YAML-based data contracts | Implemented |
| Data validation and rejected-record quarantine | Implemented |
| PostgreSQL staging and upserts | Implemented |
| Incremental ingestion and source-specific watermarks | Implemented |
| Schema evolution | Implemented |
| Schema compatibility checker | Implemented |
| Ingestion audit logging | Implemented |
| Meter-reading source lineage | Implemented |
| Curated data layer | Planned — Stage 2 |
| Advanced SQL transformation pipelines | Planned — Stage 2 |
| PySpark distributed processing | Planned — Stage 2 |
| Microsoft Purview integration | Planned — governance stage |
| Workflow orchestration and automation | Planned |
| Analytics and reporting | Planned |

## 4. Architecture

### Stage 1: Multi-source data integration

The current architecture separates source-specific extraction from shared validation, loading, and audit processes.

```text
       ENERGY DATA SOURCES
  +---------+---------+---------+
  |         |         |         |
 CSV       JSON      XML    Local REST API
  |         |         |         |
  +---------+---------+---------+
                    |
                    v
          PYTHON INGESTION FRAMEWORK
                    |
          +---------+----------+
          |                    |
          v                    v
      Extraction          YAML Contracts
          |                    |
          +---------+----------+
                    |
                    v
            DATA VALIDATION
                    |
             +------+------+
             |             |
             v             v
       Accepted Data   Rejected Data
             |             |
             v             v
       PostgreSQL      JSON Quarantine
        STAGING
             |
       +-----+----------------+
       |          |           |
       v          v           v
     Upserts    Audit      Watermarks
                Logging
       |
       v
  Record-level source lineage
  (meter readings)
```

The current PostgreSQL implementation uses a `staging` schema for validated operational records and an `audit` schema for ingestion run information.

A separate curated data layer is planned for Stage 2. It is not yet part of the implemented architecture.

### Design principles

The ingestion framework follows several design principles:

1. **Separation of concerns:** source-specific readers are separated from common validation and loading logic.
2. **Metadata-driven processing:** YAML contracts describe datasets, fields, data types, nullability, and primary keys.
3. **Data quality at ingestion:** invalid records are rejected and retained for investigation rather than silently discarded.
4. **Incremental processing:** source-specific watermarks reduce unnecessary reprocessing.
5. **Database consistency:** accepted-record loading, watermark updates, and successful audit completion are handled transactionally.
6. **Traceability:** meter-reading records retain information about their source and ingestion run.

## 5. Technology stack

| Component | Technology |
|---|---|
| Programming language | Python 3.11 |
| Database | PostgreSQL 14.7 (tested environment) |
| Data processing | Pandas |
| Database connectivity | SQLAlchemy |
| Metadata and contracts | YAML |
| Data formats | CSV, JSON, XML |
| API integration | Python HTTP/REST demonstration |
| Testing | Pytest |
| Development environment | Windows, Conda, PowerShell |
| Version control | Git and GitHub |

PostgreSQL remains the primary relational database throughout the project.

## 6. Implemented features

### 6.1 Multi-source ingestion

The framework supports four source types:

- **CSV:** structured customer and operational datasets.
- **JSON:** structured smart-meter readings.
- **XML:** hierarchical operational data.
- **REST JSON:** records retrieved from a local HTTP demonstration endpoint.

Each source has its own extraction logic, while downstream processing uses a common ingestion workflow.

The REST integration uses a locally hosted simulated energy API. It demonstrates HTTP-based ingestion without relying on an external utility service.

### 6.2 Metadata-driven data contracts

Dataset definitions are maintained in YAML contracts.

Contracts describe:

- Dataset identity.
- Source system.
- Field names.
- Expected data types.
- Nullability.
- Primary keys.
- Dataset-specific validation requirements.

This approach separates dataset configuration from the shared ingestion code.

New datasets can be introduced by defining their contracts and providing an appropriate source reader, rather than building an entirely separate ingestion pipeline.

### 6.3 Data validation and quarantine

Incoming records are validated against their dataset contracts.

Validation includes:

- Required-field checks.
- Data-type conversion.
- Nullability checks.
- Timestamp parsing.
- Dataset-specific business rules.
- Numeric and other field-level validation.

Accepted records proceed to PostgreSQL. Rejected records are written to JSON files under `data/rejected/`, preserving information for investigation and potential remediation.

### 6.4 PostgreSQL loading and upserts

Accepted records are loaded into PostgreSQL staging tables.

The framework uses the primary keys declared in the dataset contracts to perform database upserts. This supports repeatable ingestion without creating duplicate business records for the same declared key.

The implementation also records ingestion metadata where applicable.

### 6.5 Incremental ingestion and watermarks

The framework maintains source-specific watermarks for incremental meter-reading ingestion.

The implementation:

- Tracks progress independently for each source.
- Uses a 15-minute lookback overlap.
- Filters records based on their source timestamps.
- Updates watermarks after successful loading.
- Maintains audit information for ingestion runs.

The overlap helps accommodate some late-arriving records and timestamp-related variation.

**Important limitation:** a 15-minute overlap does not guarantee detection of older corrections. The current watermark is calculated using the maximum parseable source timestamp in the extracted dataset, including records that may subsequently fail other validation checks. Rejected records therefore require appropriate investigation and reprocessing. Future improvements could include explicit rejected-record reprocessing, source `updated_at` tracking, change data capture (CDC), and periodic reconciliation.

### 6.6 Schema evolution and compatibility

The project demonstrates controlled schema evolution through versioned dataset contracts and corresponding PostgreSQL schema changes.

For example, the meter-reading dataset was extended with optional fields:

- `voltage_v`: measured electrical voltage.
- `power_factor`: electrical power factor.

The validation framework accommodates missing nullable fields while continuing to enforce required fields and data types.

A schema compatibility checker compares contract versions and identifies changes such as:

- Adding optional or required fields.
- Removing fields.
- Changing data types.
- Changing nullability.
- Changing primary-key definitions.

This is an initial compatibility assessment tool, not a complete enterprise schema governance framework. In particular, its current primary-key comparison does not detect changes in column ordering alone.

### 6.7 Audit logging and source lineage

The ingestion framework maintains audit records for pipeline execution, including run status and processing outcomes.

For meter-reading records, the implementation also captures:

- `source_name`: the physical source file or endpoint.
- `ingestion_run_id`: the audit run associated with the record's most recent insert or update.

This provides record-level source traceability for the meter-reading dataset.

It should not be confused with full enterprise data lineage. Transformation-level, column-level, and reporting-level lineage have not yet been implemented.

## 7. Repository structure

The main project implementation is contained in the `Enterprise_Energy_Platform/` directory.

```text
Enterprise_Energy_Platform/
│
├── data/
│   ├── raw/                  # Synthetic source datasets
│   └── rejected/             # Rejected records in JSON format
│
├── governance/
│   └── metadata/             # YAML dataset contracts
│
├── sql/                      # PostgreSQL DDL and migrations
│
├── src/
│   ├── config.py             # Project and database configuration
│   └── ingestion/
│       ├── pipeline.py       # Shared ingestion pipeline
│       ├── readers.py        # CSV, JSON, XML and REST readers
│       ├── contracts.py      # Contract loading and validation
│       ├── loader.py         # PostgreSQL loading and audit operations
│       ├── watermarks.py     # Incremental ingestion state
│       ├── schema_compatibility.py
│       └── demo_energy_api.py # Local simulated REST API
│
├── tests/                    # Automated tests
│
├── .env.example              # Example environment configuration
├── environment.yml           # Conda environment definition
└── requirements.txt          # Python dependencies
```

The tree above highlights the principal project components; individual files and supporting modules may evolve as subsequent stages are developed.

## 8. Installation and setup

The project was developed and tested in a local Windows environment.

### 8.1 Prerequisites

- Windows 10 or 11.
- Miniconda or Anaconda.
- Python 3.11 through the project Conda environment.
- PostgreSQL 14.7 (tested configuration).
- Git.
- PowerShell.

### 8.2 Clone the repository

```powershell
git clone https://github.com/mashahin/Enterprise_Energy_Platform.git
cd Enterprise_Energy_Platform
cd Enterprise_Energy_Platform
```

The second directory change enters the main project directory.

### 8.3 Create the Conda environment

```powershell
conda env create -f environment.yml
conda activate enterprise-energy
```

If the environment already exists:

```powershell
conda activate enterprise-energy
```

Alternatively, install dependencies from `requirements.txt` in a compatible Python environment:

```powershell
pip install -r requirements.txt
```

### 8.4 Configure PostgreSQL

Create the project database and user using a PostgreSQL administrator account.

```sql
CREATE USER energy_user WITH PASSWORD 'replace_with_a_strong_password';

CREATE DATABASE energy_platform OWNER energy_user;
```

Use a strong local password. Do not commit credentials to Git.

Copy `.env.example` to `.env` and configure the database connection string.

For example:

```text
DATABASE_URL=postgresql+psycopg2://energy_user:YOUR_PASSWORD@localhost:5432/energy_platform
```

Adjust the connection details to match your local installation.

### 8.5 Apply database migrations

The SQL migration files are maintained in the project's `sql/` directory.

Inspect the available scripts:

```powershell
Get-ChildItem .\sql
```

Apply the migration scripts in their intended order using `psql`. For example:

```powershell
& "C:\PostgreSQL\14\bin\psql.exe" -U energy_user -d energy_platform -v ON_ERROR_STOP=1 -f .\sql\003_add_source_lineage.sql
```

If PostgreSQL is installed in a different location, adjust the executable path.

Apply any prerequisite migrations before migration `003`. Do not reapply migrations blindly to an existing database.

## 9. Running the ingestion pipeline

Run the pipeline from the main project directory with the `enterprise-energy` environment active.

### 9.1 Start the local REST demonstration API

Open a separate PowerShell terminal, activate the environment, navigate to the project directory, and start the local API:

```powershell
conda activate enterprise-energy

python -m src.ingestion.demo_energy_api
```

The demonstration endpoint is:

```text
http://127.0.0.1:8000/api/v1/meter-readings
```

Keep this terminal running while executing the ingestion pipeline.

### 9.2 Execute the ingestion pipeline

In the project terminal:

```powershell
conda activate enterprise-energy

python -m src.ingestion.pipeline
```

The pipeline processes the configured customer and meter-reading sources, including CSV, JSON, XML, and the local REST endpoint.

### 9.3 Review the results

The pipeline reports processing information such as:

- Dataset name.
- Records received.
- Records accepted.
- Records rejected.
- Records loaded.
- Ingestion run ID.
- Watermark, where applicable.

Rejected records are retained under:

```text
data/rejected/
```

PostgreSQL staging and audit tables can be inspected using pgAdmin or `psql`.

## 10. Testing

The project uses Pytest for automated testing.

Run the tests from the main project directory:

```powershell
python -m pytest -q
```

At the documented Stage 1 checkpoint, the test suite reported:

```text
12 passed
```

The tests cover selected ingestion, validation, schema compatibility, database loading, and lineage behaviours.

This result demonstrates successful execution of the current test suite; it is not a claim of exhaustive testing or production readiness.

## 11. Known limitations

The current implementation is a development and portfolio project. Its scope is deliberately bounded.

Known limitations include:

- The REST API is simulated locally rather than connected to a live utility system.
- Pagination and streaming ingestion are not implemented.
- The watermark overlap has a bounded correction window.
- Rejected-record remediation and reprocessing are not yet fully automated.
- Record-level lineage is implemented for meter readings only.
- The schema compatibility checker covers selected structural changes rather than every possible schema-governance scenario.
- Workflow orchestration, enterprise secrets management, and production deployment controls are not yet implemented.
- The platform does not yet provide a curated analytical data layer.

These limitations provide a basis for the next development stages.

## 12. Development roadmap

The project is organized into five broad stages.

| Stage | Focus | Planned capabilities |
|---|---|---|
| 1 | Data integration | Multi-source ingestion, contracts, validation, incremental loading, audit and lineage foundations |
| 2 | Data engineering | Advanced SQL transformations, curated datasets, reusable ETL and PySpark processing |
| 3 | Data management and governance | Metadata cataloguing, data classification, governance workflows and Microsoft Purview integration |
| 4 | Automation | Workflow orchestration, scheduling, monitoring, operational alerts and recovery |
| 5 | Analytics | Analytical data models, energy consumption analysis, reporting and advanced analytics |

### Stage 2: Data engineering

The next stage will extend the existing PostgreSQL environment rather than replace it.

The planned architecture will distinguish:

- **Raw:** source data retained in its original or minimally processed form.
- **Staging:** validated and standardized operational records.
- **Curated:** business-ready datasets designed for analysis and reporting.

The existing `data/raw/` file landing area and PostgreSQL `staging` schema will be reviewed before introducing any additional database structures.

Stage 2 will also explore advanced SQL transformations, reusable ETL workflows, PySpark processing, and performance comparisons between PostgreSQL and distributed processing.

### Stage 3: Data management and governance

The project will build on the metadata and traceability foundations established in Stage 1.

Microsoft Purview is planned as a future governance integration, not a component currently deployed in the local environment.

The objective will be to introduce a more formal approach to metadata discovery, classification, cataloguing, and lineage management.

## 13. Data security and responsible use

- All supplied sample datasets are synthetic.
- No real customer or utility operational data is included intentionally.
- Database credentials and API tokens must be kept outside source control.
- Real energy-sector deployments would require appropriate access controls, privacy protections, retention policies, monitoring, and security reviews.
- External APIs should only be accessed where the user has appropriate authorization.

## 14. Project status and scope

**Project status: Stage 1 completed.**

This repository documents an evolving, independently developed energy data platform. The current implementation demonstrates practical data engineering foundations using Python and PostgreSQL.

Subsequent stages will extend the platform toward curated data products, distributed processing, enterprise governance, automation, and analytics.

The project is intended to demonstrate engineering concepts and implementation practices using synthetic data. It should not be interpreted as a production utility platform or as a representation of any organization's internal systems.

## 15. Author and repository

**Author:** Muhammad Shahin, PhD

**GitHub repository:**  
https://github.com/mashahin/Enterprise_Energy_Platform

**Primary technologies:** Python · PostgreSQL · SQL · Pandas · SQLAlchemy · YAML · Pytest

**Project focus:** Enterprise Data Engineering · Data Integration · Data Quality · Data Governance Foundations · Energy Data