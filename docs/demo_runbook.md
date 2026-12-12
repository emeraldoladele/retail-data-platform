# Project Demonstration Runbook

## 1. Purpose

This document provides a step-by-step guide for demonstrating the Online Retail Data Platform developed as part of the Data Engineering DSA 2.0 Capstone Project.

The demonstration covers the data extraction and loading process, PostgreSQL data warehouse, dbt transformations, data quality investigations, and SQL business analysis.

The objective is to demonstrate how data moves from the source database through the ETL pipeline and transformation layers to produce analytical datasets for business reporting.

## 2. Demonstration Preparation

Before starting the demonstration, ensure that the following are available:

- The project repository.
- Python virtual environment.
- Configured source PostgreSQL database connection.
- Configured PostgreSQL data warehouse (`retail_dw`).
- Required environment variables in the local `.env` file.
- Configured dbt profile.
- pgAdmin for inspecting the source and warehouse databases.
- Project documentation in the `docs/` directory.

## 3. Starting the Demonstration

Open PowerShell and navigate to the project directory:

```powershell
cd C:\Users\ALO\retail-data-platform
```

Activate the Python virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Confirm that the terminal displays `(.venv)` before the PowerShell prompt.

The project uses two PostgreSQL databases:

- Source database: Contains the original online retail data and is accessed in read-only mode.
- Data warehouse: The local retail_dw database receives the extracted data and stores the transformed analytical models.

Open pgAdmin and ensure that both database connections are available:

- `CAPSTONE_SUPABASE_SOURCE`
- `retail_dw`

The Python environment variables and dbt profile should already be configured before the demonstration begins.

## 4. Demonstrating the Python ETL Pipeline

Explain that the Python ETL pipeline extracts data from the source PostgreSQL database and loads it into the local data warehouse.

From the project root directory, run:

```powershell
python .\src\extract_source_data.py
```

During execution, point out the following activities in the terminal output:

1. Connection to the source PostgreSQL database.
2. Connection to the retail_dw data warehouse.
3. Retrieval of the incremental load watermarks.
4. Extraction of new or updated records from the source tables.
5. Loading of extracted records into the warehouse staging schema.
6. Full refresh of the categories and products tables.
7. Recording of the pipeline execution status and number of processed records.

The pipeline also uses chunked extraction for the order_items table, retry handling for database operations, and watermark management to support reliable incremental loading.

A successful execution should display a successful pipeline status without an error message.

### 4.1 Demonstrating Pipeline Failure and Recovery

The pipeline records both successful and failed executions in the `monitoring.pipeline_runs` table. This provides an audit trail of pipeline activity and makes it possible to investigate failures.

The execution history contains two examples of failure and recovery:

**Example 1: Intentional failure test**

- Run ID 2: The pipeline recorded a failed execution with the error message `Intentional failure test`.
- Run ID 3: The subsequent execution completed successfully, processing 7,565 records.

**Example 2: Actual data-handling failure**

- Run ID 4: The pipeline failed because a missing payment timestamp was passed to PostgreSQL as `NaT`, which could not be converted to a timestamp.
- Run ID 5: The subsequent execution completed successfully, processing 1,666 records.

To demonstrate these events, execute the following query in pgAdmin:

```sql
SELECT
    run_id,
    pipeline_name,
    start_time,
    end_time,
    status,
    records_processed,
    error_message
FROM monitoring.pipeline_runs
WHERE run_id IN (2, 3, 4, 5)
ORDER BY run_id;
```

Explain that the monitoring table preserves the execution history, including the error messages from failed runs and the results of subsequent successful executions.

This demonstrates the pipeline's ability to record failures and recover through subsequent executions.

## 5. Verifying the ETL Results

After the ETL pipeline completes, open pgAdmin and connect to the `retail_dw` database.

Expand the database and locate the `staging` schema. Show the tables created by the extraction and loading process.

To demonstrate that records were loaded, execute the following SQL query:

```sql
SELECT
    'addresses' AS table_name, COUNT(*) AS row_count
FROM staging.addresses

UNION ALL

SELECT 'categories', COUNT(*) FROM staging.categories

UNION ALL

SELECT 'customers', COUNT(*) FROM staging.customers

UNION ALL

SELECT 'order_items', COUNT(*) FROM staging.order_items

UNION ALL

SELECT 'orders', COUNT(*) FROM staging.orders

UNION ALL

SELECT 'payments', COUNT(*) FROM staging.payments

UNION ALL

SELECT 'products', COUNT(*) FROM staging.products

ORDER BY table_name;
```

Explain that these counts provide a quick overview of the records currently stored in the staging tables.

Next, expand the monitoring schema in pgAdmin and inspect the ETL execution history and watermark records. Show how these records provide visibility into pipeline execution and incremental extraction progress.

Explain that:

- The ETL run records provide information about pipeline executions, including their status and number of processed records.
- The watermark records store the last successfully processed timestamps for incremental tables.
- These records help track pipeline execution and determine where subsequent incremental extractions should resume.

## 6. Demonstrating dbt Transformations

Explain that dbt is used to transform the raw data in the warehouse staging schema into structured analytical datasets.

From the project root directory, navigate into the dbt project:

```powershell
cd .\dbt_project
```

First, verify the dbt connection:

```powershell
dbt debug
```

Next, load the customer segmentation seed file:

```powershell
dbt seed
```

Execute the dbt transformation models:

```powershell
dbt run
```

Finally, execute the data quality tests:

```powershell
dbt test
```

During the demonstration, explain the following:

1. dbt debug: Checks whether dbt can connect to the configured data warehouse.
2. dbt seed: Loads the customer segmentation CSV file into the warehouse.
3. dbt run: Executes the staging and analytical transformation models.
4. dbt test: Checks the models against the defined data quality rules.

The project contains seven staging models and six analytical models. The analytical layer includes fact and dimension tables designed to support business reporting.

The last verified dbt test execution completed successfully, with all 68 configured tests passing.

## 7. Demonstrating SQL Business Analysis

Explain that the analytical models created with dbt provide structured data for answering business questions and supporting decision-making.

Return to the project root directory:

```powershell
cd ..
```

Open the SQL analysis file: `sql/analysis_queries.sql`

Open pgAdmin, connect to retail_dw, and use the Query Tool to execute the five business analysis queries individually.

For each query:

1. Introduce the business question it addresses.
2. Explain the main tables involved.
3. Execute the SQL query.
4. Interpret the result and explain its business relevance.

Emphasise that the queries use the analytical warehouse models rather than repeatedly querying the original source database.

The five queries demonstrate how the data platform can support retail business analysis and reporting.

## 8. Demonstrating Data Quality Findings

Open the data quality report:

```text
docs/data_quality.md
```

Explain that data quality investigations were conducted to identify potential problems in the source retail dataset before and during its use for analytics.

Highlight the following findings:

1. Missing values: Some records have missing values in fields such as customer email addresses, phone numbers, payment references, payment dates, product cost prices, and address postal codes.
2. Inconsistent order statuses: The source contains different representations of the same order status, including COMPLETE, Completed, and completed.
3. Negative values: Five order items have negative quantities, and one order has a negative total.
4. Order total discrepancies: Seven orders have differences of NGN 1,500 between their recorded order totals and the calculated totals of their order items.
5. Referential integrity: The investigation found no duplicate IDs or orphan records in the relationships tested.

Explain that identifying these issues helps users understand the limitations of the source data and interpret analytical results appropriately.

The report documents the findings rather than silently changing the original source records.

## 9. Project Summary and Conclusion

Conclude the demonstration by summarising the major components of the Online Retail Data Platform:

- **Data extraction and loading:** Python extracts data from the source PostgreSQL database and loads it into the warehouse staging schema.
- **Data warehouse:** PostgreSQL stores the extracted data and provides separate staging, analytics, and monitoring schemas.
- **Data transformation:** dbt transforms the staging data into analytical models organised around fact and dimension tables.
- **Data quality:** The project includes automated dbt tests and a documented investigation of source data quality issues.
- **Business analysis:** SQL queries demonstrate how the analytical models can answer retail business questions.
- **Monitoring:** ETL execution records and watermarks support pipeline monitoring and incremental data extraction.

The project demonstrates an end-to-end data engineering workflow, from source data extraction through transformation and analytical reporting.

## 10. Demonstration Checklist

Before presenting the project, confirm the following:

- [ ] The project repository is accessible.
- [ ] The Python virtual environment is working.
- [ ] Source and warehouse database connections are available.
- [ ] The ETL pipeline executes successfully.
- [ ] Staging tables contain the expected data.
- [ ] ETL monitoring records and watermarks are available.
- [ ] Failed ETL executions and subsequent successful recovery are demonstrated.
- [ ] `dbt debug` completes successfully.
- [ ] `dbt seed` completes successfully.
- [ ] `dbt run` completes successfully.
- [ ] `dbt test` passes all configured tests.
- [ ] The five SQL business analysis queries execute successfully.
- [ ] The data quality report is available.
- [ ] The warehouse design and dbt lineage documentation are available.

