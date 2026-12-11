
import os
import logging
import pandas as pd

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from dotenv import load_dotenv


# --------------------------------------------------
# 1. LOAD ENVIRONMENT VARIABLES
# --------------------------------------------------

load_dotenv()


# --------------------------------------------------
# 2. CONFIGURE LOGGING
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# --------------------------------------------------
# 3. READ SOURCE DATABASE CREDENTIALS
# --------------------------------------------------

source_host = os.getenv("SOURCE_DB_HOST")
source_port = int(os.getenv("SOURCE_DB_PORT", "5432"))
source_database = os.getenv("SOURCE_DB_NAME")
source_username = os.getenv("SOURCE_DB_USER")
source_password = os.getenv("SOURCE_DB_PASSWORD")


# --------------------------------------------------
# 4. READ WAREHOUSE DATABASE CREDENTIALS
# --------------------------------------------------

warehouse_host = os.getenv("WAREHOUSE_DB_HOST", "localhost")
warehouse_port = int(os.getenv("WAREHOUSE_DB_PORT", "5432"))
warehouse_database = os.getenv("WAREHOUSE_DB_NAME", "retail_dw")
warehouse_username = os.getenv("WAREHOUSE_DB_USER")
warehouse_password = os.getenv("WAREHOUSE_DB_PASSWORD")


# --------------------------------------------------
# 5. VALIDATE DATABASE CREDENTIALS
# --------------------------------------------------

required_credentials = {
    "SOURCE_DB_HOST": source_host,
    "SOURCE_DB_NAME": source_database,
    "SOURCE_DB_USER": source_username,
    "SOURCE_DB_PASSWORD": source_password,
    "WAREHOUSE_DB_USER": warehouse_username,
    "WAREHOUSE_DB_PASSWORD": warehouse_password
}

missing_credentials = [
    name for name, value in required_credentials.items() if not value
]

if missing_credentials:
    raise ValueError(
        f"Missing required environment variables: "
        f"{', '.join(missing_credentials)}"
    )


# --------------------------------------------------
# 6. CREATE SOURCE DATABASE CONNECTION URL
# --------------------------------------------------

source_url = URL.create(
    drivername="postgresql+psycopg2",
    username=source_username,
    password=source_password,
    host=source_host,
    port=source_port,
    database=source_database,
    query={
        "sslmode": os.getenv("SOURCE_DB_SSLMODE", "require")
    }
)


# --------------------------------------------------
# 7. CREATE WAREHOUSE DATABASE CONNECTION URL
# --------------------------------------------------

warehouse_url = URL.create(
    drivername="postgresql+psycopg2",
    username=warehouse_username,
    password=warehouse_password,
    host=warehouse_host,
    port=warehouse_port,
    database=warehouse_database
)


# --------------------------------------------------
# 8. CREATE DATABASE ENGINES
# --------------------------------------------------

source_engine = create_engine(source_url)
warehouse_engine = create_engine(warehouse_url)


# --------------------------------------------------
# 9. DEFINE SOURCE TABLES
# --------------------------------------------------

SOURCE_TABLES = [
    "categories",
    "customers",
    "addresses",
    "products",
    "orders",
    "order_items",
    "payments"
]

CHUNK_SIZE = 1000


# --------------------------------------------------
# 10. START PIPELINE EXECUTION RECORD
# --------------------------------------------------

def start_pipeline_run():
    """
    Create a monitoring record when the pipeline starts.
    Return the generated run_id.
    """

    query = text("""
        INSERT INTO monitoring.pipeline_runs (
            pipeline_name,
            status,
            records_processed
        )
        VALUES (
            :pipeline_name,
            :status,
            :records_processed
        )
        RETURNING run_id;
    """)

    with warehouse_engine.begin() as connection:

        run_id = connection.execute(
            query,
            {
                "pipeline_name": "online_retail_etl",
                "status": "Running",
                "records_processed": 0
            }
        ).scalar_one()

    logging.info(
        "Pipeline execution started. Run ID: %s",
        run_id
    )

    return run_id


# --------------------------------------------------
# 11. MARK PIPELINE EXECUTION AS SUCCESSFUL
# --------------------------------------------------

def finish_pipeline_run(run_id, records_processed):
    """
    Update the monitoring record after successful execution.
    """

    query = text("""
        UPDATE monitoring.pipeline_runs
        SET
            end_time = CURRENT_TIMESTAMP,
            status = 'Success',
            records_processed = :records_processed
        WHERE run_id = :run_id;
    """)

    with warehouse_engine.begin() as connection:

        connection.execute(
            query,
            {
                "run_id": run_id,
                "records_processed": records_processed
            }
        )

    logging.info(
        "Pipeline run %s marked as SUCCESS.",
        run_id
    )


# --------------------------------------------------
# 12. MARK PIPELINE EXECUTION AS FAILED
# --------------------------------------------------

def fail_pipeline_run(run_id, records_processed, error_message):
    """
    Update the monitoring record after pipeline failure.
    """

    query = text("""
        UPDATE monitoring.pipeline_runs
        SET
            end_time = CURRENT_TIMESTAMP,
            status = 'Failed',
            records_processed = :records_processed,
            error_message = :error_message
        WHERE run_id = :run_id;
    """)

    with warehouse_engine.begin() as connection:

        connection.execute(
            query,
            {
                "run_id": run_id,
                "records_processed": records_processed,
                "error_message": str(error_message)[:10000]
            }
        )

    logging.info(
        "Pipeline run %s marked as FAILED.",
        run_id
    )


# --------------------------------------------------
# 13. EXTRACT A COMPLETE TABLE
# --------------------------------------------------

def extract_table(table_name):
    """
    Extract all records from a source table.
    """

    query = text(f"SELECT * FROM shop.{table_name}")

    with source_engine.connect() as connection:
        dataframe = pd.read_sql_query(query, connection)

    logging.info(
        "Extracted %s rows from shop.%s",
        len(dataframe),
        table_name
    )

    return dataframe


# --------------------------------------------------
# 14. LOAD A DATAFRAME TRANSACTIONALLY
# --------------------------------------------------

def load_table(dataframe, table_name):
    """
    Load a DataFrame into a staging table.
    Commit only if the operation succeeds.
    """

    with warehouse_engine.begin() as connection:

        dataframe.to_sql(
            name=table_name,
            con=connection,
            schema="staging",
            if_exists="replace",
            index=False,
            chunksize=CHUNK_SIZE,
            method="multi"
        )

    logging.info(
        "Loaded %s rows into staging.%s",
        len(dataframe),
        table_name
    )


# --------------------------------------------------
# 15. EXTRACT AND LOAD ORDER_ITEMS TRANSACTIONALLY
# --------------------------------------------------

def extract_and_load_order_items():
    """
    Extract order_items in batches and load all batches
    within a single warehouse transaction.
    """

    query = text("SELECT * FROM shop.order_items")

    first_chunk = True
    total_rows = 0

    with source_engine.connect() as source_connection:

        chunks = pd.read_sql_query(
            query,
            source_connection,
            chunksize=CHUNK_SIZE
        )

        with warehouse_engine.begin() as warehouse_connection:

            for chunk in chunks:

                if first_chunk:
                    load_mode = "replace"
                    first_chunk = False
                else:
                    load_mode = "append"

                chunk.to_sql(
                    name="order_items",
                    con=warehouse_connection,
                    schema="staging",
                    if_exists=load_mode,
                    index=False,
                    chunksize=CHUNK_SIZE,
                    method="multi"
                )

                total_rows += len(chunk)

                logging.info(
                    "Loaded batch of %s rows into staging.order_items",
                    len(chunk)
                )

    if first_chunk:
        raise ValueError(
            "No records were extracted from shop.order_items."
        )

    logging.info(
        "Completed order_items extraction and loading. Total rows: %s",
        total_rows
    )

    return total_rows


# --------------------------------------------------
# 16. EXTRACT AND LOAD ALL SOURCE TABLES
# --------------------------------------------------

def run_full_load():
    """
    Extract all seven source tables and load them
    into the warehouse staging schema.

    Return the total number of records loaded.
    """

    total_records_processed = 0

    for table_name in SOURCE_TABLES:

        logging.info(
            "Starting extraction and loading for %s",
            table_name
        )

        if table_name == "order_items":

            records_loaded = extract_and_load_order_items()

        else:

            dataframe = extract_table(table_name)

            load_table(dataframe, table_name)

            records_loaded = len(dataframe)

        total_records_processed += records_loaded

        logging.info(
            "Successfully completed %s",
            table_name
        )

    return total_records_processed


# --------------------------------------------------
# 17. MAIN EXECUTION
# --------------------------------------------------

run_id = None
records_processed = 0

try:

    # Test source database connection
    with source_engine.connect() as connection:

        result = connection.execute(
            text("SELECT current_database();")
        )

        logging.info(
            "Source database connected: %s",
            result.scalar()
        )

    # Test warehouse database connection
    with warehouse_engine.connect() as connection:

        result = connection.execute(
            text("SELECT current_database();")
        )

        logging.info(
            "Warehouse database connected: %s",
            result.scalar()
        )

    logging.info("Both database connections are working.")

    # Create pipeline monitoring record
    run_id = start_pipeline_run()


    # Execute full extraction and loading
    records_processed = run_full_load()

    # Mark pipeline execution as successful
    finish_pipeline_run(run_id, records_processed)

    logging.info(
        "FULL EXTRACTION AND LOADING PROCESS COMPLETED. "
        "Total records processed: %s",
        records_processed
    )


except Exception as error:

    logging.exception(
        "Extraction and loading process failed."
    )

    # Record the failure if a monitoring record was created
    if run_id is not None:

        try:

            fail_pipeline_run(
                run_id,
                records_processed,
                error
            )

        except Exception:

            logging.exception(
                "Could not update the pipeline failure record."
            )

    raise


finally:

    source_engine.dispose()
    warehouse_engine.dispose()
