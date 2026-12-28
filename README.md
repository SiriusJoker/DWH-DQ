# Data Quality Framework

## Project Overview

This project is designed to perform data quality checks in a PostgreSQL Data Warehouse.

The framework uses metadata and configuration files to define which checks should be executed and which columns should be excluded from validation.

## Tech Stack

- Python
- PostgreSQL
- SQLAlchemy
- PyYAML
- uv
- python-dotenv

## Project Structure

```text
DWH_DQ/
├── src/
│   └── dwh_dq/
│       ├── main.py
│       ├── database.py
│       ├── __init__.py
│       ├── checks/
│       │   ├── null_checks.py
│       │   └── __init__.py
│       └── metadata/
│       │   ├── config.py
│       │   └── __init__.py
├── config/
│   ├── dq_config.yaml
│   └── metadata.json
├── logs/
├── .env
├── .gitignore
├── pyproject.toml
└── README.md
```

## Configuration

### Environment Variables

Database connection settings are stored in the `.env` file.

### Metadata

The `metadata.json` file contains information about database schemas, tables, and columns.

### Data Quality Configuration

The `dq_config.yaml` file defines the data quality rules and their parameters.

## Data Quality Checks

### NULL Check

The NULL check identifies columns containing NULL values.

The check can be configured to:
- Enable or disable validation.
- Define the scope of validation.
- Exclude specific columns from validation.

## Logging

Execution results are written to:

```text
logs/data_quality.log
```

The log contains information about executed checks, their results, and encountered errors.