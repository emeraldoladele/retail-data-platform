
# Online Retail Data Platform

## Project Overview

This project implements an end-to-end data engineering platform using an online retail dataset hosted in a Supabase PostgreSQL database.

The platform uses Python to extract data from the source database and load it into a separate PostgreSQL data warehouse. It implements full and incremental data loading, ETL monitoring, and watermark management.

The extracted data is transformed using dbt into staging and analytical models, including fact and dimension tables. The project also incorporates data quality investigations and SQL-based business analysis to support retail reporting and decision-making.

## Project Objectives

- Extract data from a Supabase PostgreSQL source database.
- Load extracted data into a separate PostgreSQL data warehouse using Python.
- Implement full and incremental data loading strategies.
- Maintain ETL execution records and incremental watermarks.
- Implement reliable and repeatable data loading using primary-key-based upserts.
- Build a staging layer for extracted source data.
- Develop a dimensional data model using fact and dimension tables.
- Transform and test warehouse data using dbt.
- Implement data quality checks and document identified data issues.
- Perform SQL-based business analysis to generate useful retail insights.

## Architecture

```text
Supabase PostgreSQL Source
          |
          v
     Python ETL Pipeline
          |
          v
PostgreSQL Data Warehouse
          |
          +---------------------------+
          |                           |
          v                           v
     Staging Schema             Monitoring Schema
          |                     (ETL Runs and
          |                      Watermarks)
          v
   dbt Transformations
          |
          v
     Analytics Schema
          |
          v
 Fact and Dimension Models
          |
          v
 SQL Business Analysis
```


## Technologies

- Python 3.12
- PostgreSQL
- Supabase
- pandas
- SQLAlchemy
- psycopg2
- dbt Core
- dbt-postgres
- SQL
- Git and GitHub

## Project Structure

```text
retail-data-platform/
|
|-- data/                         Project data files
|
|-- dbt_project/
|   |-- models/
|   |   |-- staging/              dbt staging models
|   |   |-- marts/                Fact and dimension models
|   |-- seeds/                    Customer segmentation seed
|   |-- macros/                   Custom dbt macros
|   |-- dbt_project.yml
|
|-- docs/
|   |-- data_quality.md
|   |-- warehouse_design.md
|   |-- warehouse_relationships.md
|   |-- warehouse_table_definitions.md
|   |-- dbt_lineage_graph.png
|   |-- warehouse_erd.md
|   |-- demo_runbook.md
|
|-- sql/
|   |-- analysis_queries.sql
|
|-- src/
|   |-- extract_source_data.py
|   |-- inspect_source_schema.py
|   |-- inspect_source_tables.py
|   |-- inspect_source_nulls.py
|   |-- inspect_source_duplicates.py
|   |-- inspect_source_relationships.py
|   |-- inspect_source_values.py
|   |-- inspect_source_numeric_values.py
|   |-- inspect_invalid_numeric_records.py
|   |-- inspect_order_total_reconciliation.py
|   |-- inspect_affected_order_payments.py
|   |-- test_source_connection.py
|   |-- test_warehouse_connection.py
|
|-- tests/                        Reserved for project tests
|-- logs/                         Pipeline logs
|-- .env.example                  Environment variable template
|-- .gitignore
|-- requirements.txt
|-- README.md
```

## Data Sources

The project uses an online retail dataset hosted in a Supabase PostgreSQL database.

The source database contains seven tables:

- categories
- customers
- addresses
- products
- orders
- order_items
- payments

The source database is treated as read-only. All extracted data is loaded into the project's separate PostgreSQL data warehouse, where subsequent transformations and analytical modelling are performed.

## ETL Pipeline

The ETL pipeline is implemented in Python and is responsible for extracting data from the source PostgreSQL database and loading it into the warehouse.

### ETL Tool Selection

Python was selected as the ETL implementation option instead of Airbyte because it provides direct control over the extraction and loading logic required for this project.

The implementation allows custom management of incremental extraction watermarks, lookback windows, chunked processing of order_items, primary-key-based upserts, and database-operation retries.

Python also provides flexibility in handling missing values and recording detailed pipeline execution information. These capabilities made it suitable for implementing and demonstrating the specific ETL requirements of this capstone project.

The pipeline includes the following capabilities:

- Full refresh loading for selected reference tables.
- Incremental extraction using the `updated_at` column.
- Watermark management to track extraction progress.
- A lookback window to capture records that may have been updated slightly earlier than the saved watermark.
- Chunked extraction and processing of order_items.
- Idempotent loading through primary-key-based upserts.
- Retry handling for temporary database-operation failures.
- Conversion of missing Pandas values to database-compatible NULL values.
- ETL execution logging and monitoring.
- Recording of pipeline status and processed record counts.

The pipeline uses the `monitoring` schema to maintain ETL execution records and incremental watermarks.

### Running the ETL Pipeline

From the project root, activate the virtual environment and execute:

```powershell
.\.venv\Scripts\Activate.ps1
python .\src\extract_source_data.py
```

## Data Warehouse

The project uses a PostgreSQL database named `retail_dw`.

The warehouse is organised into three schemas:

- `staging`: Stores data extracted from the source database.
- `analytics`: Contains transformed data models for business analysis.
- `monitoring`: Stores ETL execution records and incremental watermarks.

The analytics schema follows a dimensional modelling approach using fact and dimension tables. Surrogate keys and documented fact grains support the design of the analytical models.

Further details are provided in the warehouse design, relationship, and table definition documents in the `docs/` directory.

### Warehouse Entity Relationship Diagram

The following diagram illustrates the relationships between the three fact tables and three dimension tables in the analytics schema.

For the complete diagram and design notes, see [Warehouse ERD](docs/warehouse_erd.md).

```mermaid
erDiagram
    dim_customer ||--o{ fact_orders : "customer_key"
    dim_customer ||--o{ fact_order_items : "customer_key"
    dim_customer ||--o{ fact_payments : "customer_key"

    dim_product ||--o{ fact_order_items : "product_key"

    dim_date ||--o{ fact_orders : "order_date_key"
    dim_date ||--o{ fact_order_items : "order_date_key"

    dim_customer {
        BIGINT customer_key PK
        INTEGER customer_id
        VARCHAR first_name
        VARCHAR last_name
    }

    dim_product {
        BIGINT product_key PK
        INTEGER product_id
        VARCHAR product_name
        INTEGER category_id
    }

    dim_date {
        INTEGER date_key PK
        DATE full_date
        INTEGER month
        INTEGER quarter
        INTEGER year
    }

    fact_orders {
        BIGINT order_key PK
        INTEGER order_id
        BIGINT customer_key FK
        INTEGER order_date_key FK
        NUMERIC total_amount
    }

    fact_order_items {
        BIGINT order_item_key PK
        INTEGER order_item_id
        BIGINT customer_key FK
        BIGINT product_key FK
        INTEGER order_date_key FK
        NUMERIC net_amount
    }

    fact_payments {
        BIGINT payment_key PK
        INTEGER payment_id
        BIGINT customer_key FK
        INTEGER payment_date_key
        NUMERIC amount
        VARCHAR payment_status
    }
```

## dbt Transformations

dbt is used to transform data in the staging layer into analytical models.

The dbt project contains:

- Staging models for the source tables.
- Fact and dimension models in the analytics layer.
- An incremental fact model.
- A customer segmentation seed.
- Schema and data quality tests.
- Model documentation and lineage.

### Running dbt

From the project root:

```powershell
cd .\dbt_project
dbt debug
dbt seed
dbt run
dbt test
```
The dbt project uses the `retail_data_platform` profile. The profile must be configured locally with the appropriate warehouse connection details. Database credentials should not be committed to Git.

The dbt profile is configured separately from the project's `.env` file.

## SQL Business Analysis

The project includes five SQL business analysis queries designed to answer questions about the online retail dataset.

The queries cover retail business performance and are available in:

`sql/analysis_queries.sql`

The queries demonstrate the application of SQL joins, aggregations, filtering, and analytical calculations to answer business questions using the warehouse data.

## Data Quality

Data quality investigations were conducted on the source dataset to identify potential issues that could affect the reliability of analytical results.

The investigations cover:

- Missing values.
- Duplicate records.
- Invalid numeric values.
- Referential integrity.
- Inconsistent categorical values.
- Order total and order item reconciliation.
- Order and payment relationships.

The findings, identified issues, and relevant observations are documented in:

`docs/data_quality.md`

## Environment Configuration

The project uses environment variables to manage database connection settings.

A template is provided in `.env.example`. Create a local `.env` file using this template and supply the appropriate source and warehouse database credentials.

The configuration variables include:

- `SOURCE_DB_HOST`
- `SOURCE_DB_PORT`
- `SOURCE_DB_NAME`
- `SOURCE_DB_USER`
- `SOURCE_DB_PASSWORD`
- `WAREHOUSE_DB_HOST`
- `WAREHOUSE_DB_PORT`
- `WAREHOUSE_DB_NAME`
- `WAREHOUSE_DB_USER`
- `WAREHOUSE_DB_PASSWORD`

Never commit the `.env` file or expose database credentials in project documentation.

## Installation

Clone the repository:

```powershell
git clone <repository-url>
cd retail-data-platform
```

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the required dependencies:

```powershell
pip install -r requirements.txt
```

Configure the source and warehouse database credentials in the local `.env` file and configure the dbt profile before running the pipeline.

## Project Status

The core components of the data platform have been implemented, including the Python ETL pipeline, PostgreSQL data warehouse, dbt transformations, dimensional models, data quality investigations, and SQL business analyses.

Project documentation, final validation, and submission preparation are being completed.
