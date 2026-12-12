
import os
import logging
import time
import pandas as pd
from datetime import timedelta

from functools import wraps
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import OperationalError, DBAPIError
from dotenv import load_dotenv


# --------------------------------------------------
# 1. LOAD ENVIRONMENT VARIABLES
# --------------------------------------------------

load_dotenv()


# --------------------------------------------------
# 2. CONFIGURE LOGGING
# --------------------------------------------------

os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(
            os.path.join("logs", "etl_pipeline.log"),
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)
# --------------------------------------------------
# RETRY DECORATOR FOR DATABASE OPERATIONS
# --------------------------------------------------

def retry_database_operation(max_attempts=3, delay=2):
    """
    Retry a database operation when a temporary
    database connection error occurs.
    """

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            for attempt in range(1, max_attempts + 1):

                try:
                    return function(*args, **kwargs)

                except (OperationalError, DBAPIError) as error:
                    if (
                        not isinstance(error, OperationalError)
                        and not error.connection_invalidated
                    ):
                        raise                    
                    if attempt == max_attempts:
                        logging.error(
                            "%s failed after %s attempts.",
                            function.__name__,
                            max_attempts
                        )
                        raise

                    logging.warning(
                        "%s failed on attempt %s of %s. "
                        "Retrying in %s seconds. Error: %s",
                        function.__name__,
                        attempt,
                        max_attempts,
                        delay,
                        error
                    )

                    time.sleep(delay)

        return wrapper

    return decorator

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
LOOKBACK_HOURS = 48
# Tables that support incremental extraction
INCREMENTAL_TABLES = [
    "customers",
    "addresses",
    "orders",
    "order_items",
    "payments"
]

# Tables that must be fully refreshed
FULL_LOAD_ONLY_TABLES = [
    "categories",
    "products"
]
def get_source_extraction_cutoff():
    """
    Capture the source database timestamp to use
    as a consistent extraction cutoff for the current run.
    """

    query = text("SELECT CURRENT_TIMESTAMP;")

    with source_engine.connect() as connection:
        cutoff = connection.execute(query).scalar_one()

    logging.info(
        "Source extraction cutoff: %s",
        cutoff
    )

    return cutoff
# --------------------------------------------------
# 10. GET LAST SUCCESSFUL WATERMARK
# --------------------------------------------------

def get_watermark(table_name):
    """
    Retrieve the last successfully processed timestamp
    for a source table.
    """

    query = text("""
        SELECT last_updated_at
        FROM monitoring.etl_watermarks
        WHERE table_name = :table_name;
    """)

    with warehouse_engine.connect() as connection:

        watermark = connection.execute(
            query,
            {"table_name": table_name}
        ).scalar_one_or_none()

    logging.info(
        "Retrieved watermark for %s: %s",
        table_name,
        watermark
    )

    return watermark

# --------------------------------------------------
# SAVE OR UPDATE WATERMARK
# --------------------------------------------------

def save_watermark(
    table_name,
    last_updated_at,
    run_id,
    connection
):
    """
    Save the latest successfully processed timestamp
    using an existing database transaction.
    """

    query = text("""
        INSERT INTO monitoring.etl_watermarks (
            table_name,
            last_updated_at,
            last_run_id,
            updated_at
        )
        VALUES (
            :table_name,
            :last_updated_at,
            :run_id,
            CURRENT_TIMESTAMP
        )
        ON CONFLICT (table_name)
        DO UPDATE SET
            last_updated_at = GREATEST(
                monitoring.etl_watermarks.last_updated_at,
                EXCLUDED.last_updated_at
            ),
            last_run_id = EXCLUDED.last_run_id,
            updated_at = CURRENT_TIMESTAMP;
    """)

    connection.execute(
        query,
        {
            "table_name": table_name,
            "last_updated_at": last_updated_at,
            "run_id": run_id
        }
    )

    logging.info(
        "Watermark updated for %s: %s",
        table_name,
        last_updated_at
    )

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

# --------------------------------------------------
# EXTRACT NEW AND UPDATED RECORDS
# --------------------------------------------------

def extract_incremental_table(table_name, extraction_cutoff):
    """
    Extract incremental records using a 48-hour lookback.

    Future-dated records are retained for loading.
    """

    watermark = get_watermark(table_name)

    if watermark is None:
        query = text(f"""
            SELECT *
            FROM shop.{table_name}
            ORDER BY updated_at
        """)

        params = {}

        logging.info(
            "No watermark found for %s. Performing initial extraction.",
            table_name
        )

    else:
        extraction_start = (
            watermark - timedelta(hours=LOOKBACK_HOURS)
        )

        query = text(f"""
            SELECT *
            FROM shop.{table_name}
            WHERE updated_at >= :extraction_start
            ORDER BY updated_at
        """)

        params = {
            "extraction_start": extraction_start
        }

        logging.info(
            "Extracting %s from %s with a %s-hour lookback. "
            "Source cutoff: %s",
            table_name,
            extraction_start,
            LOOKBACK_HOURS,
            extraction_cutoff
        )

    with source_engine.connect() as connection:
        dataframe = pd.read_sql_query(
            query,
            connection,
            params=params
        )

    return dataframe
def extract_incremental_table_chunks(table_name, extraction_cutoff):
    """
    Extract incremental records in batches.

    Uses a 48-hour lookback to capture late-arriving records.
    Future-dated records are retained for loading.
    """

    watermark = get_watermark(table_name)

    if watermark is None:
        query = text(f"""
            SELECT *
            FROM shop.{table_name}
            ORDER BY updated_at
        """)

        params = {}

        logging.info(
            "No watermark found for %s. Performing initial extraction.",
            table_name
        )

    else:
        extraction_start = (
            watermark - timedelta(hours=LOOKBACK_HOURS)
        )

        query = text(f"""
            SELECT *
            FROM shop.{table_name}
            WHERE updated_at >= :extraction_start
            ORDER BY updated_at
        """)

        params = {
            "extraction_start": extraction_start
        }

        logging.info(
            "Extracting %s from %s with a %s-hour lookback. "
            "Source cutoff: %s",
            table_name,
            extraction_start,
            LOOKBACK_HOURS,
            extraction_cutoff
        )

    source_connection = source_engine.connect()

    try:
        chunks = pd.read_sql_query(
            query,
            source_connection,
            params=params,
            chunksize=CHUNK_SIZE
        )

        return chunks, source_connection

    except Exception:
        source_connection.close()
        raise
# --------------------------------------------------
# LOAD INCREMENTAL DATA
# --------------------------------------------------
@retry_database_operation(max_attempts=3, delay=2)
def load_incremental_table(table_name, run_id, extraction_cutoff):
    """
    Extract new or updated records, upsert them into staging,
    and save a watermark that does not exceed the source cutoff.

    Future-dated records are loaded but are not used to advance
    the watermark.
    """

    total_loaded = 0
    latest_timestamp = None

    if table_name == "order_items":

        chunks, source_connection = extract_incremental_table_chunks(
            table_name,
            extraction_cutoff
        )

        try:
            with warehouse_engine.begin() as connection:

                for batch in chunks:

                    if batch.empty:
                        continue

                    # Load every record, including future-dated records.
                    total_loaded += upsert_table(
                        batch,
                        table_name,
                        connection
                    )

                    # Use only timestamps at or before the source cutoff
                    # when calculating the next watermark.
                    eligible_timestamps = batch.loc[
                        batch["updated_at"] <= extraction_cutoff,
                        "updated_at"
                    ]

                    if not eligible_timestamps.empty:
                        batch_timestamp = eligible_timestamps.max()

                        if (
                            latest_timestamp is None
                            or batch_timestamp > latest_timestamp
                        ):
                            latest_timestamp = batch_timestamp

                if latest_timestamp is not None:
                    save_watermark(
                        table_name,
                        latest_timestamp,
                        run_id,
                        connection
                    )

        finally:
            source_connection.close()

    else:

        dataframe = extract_incremental_table(
            table_name,
            extraction_cutoff
        )

        if dataframe.empty:
            logging.info(
                "No new or updated records found for %s.",
                table_name
            )
            return 0

        # Load every extracted record.
        with warehouse_engine.begin() as connection:

            for start in range(0, len(dataframe), CHUNK_SIZE):

                batch = dataframe.iloc[
                    start:start + CHUNK_SIZE
                ]

                total_loaded += upsert_table(
                    batch,
                    table_name,
                    connection
                )

            # Calculate the watermark using only non-future timestamps.
            eligible_timestamps = dataframe.loc[
                dataframe["updated_at"] <= extraction_cutoff,
                "updated_at"
            ]

            if not eligible_timestamps.empty:
                latest_timestamp = eligible_timestamps.max()

                save_watermark(
                    table_name,
                    latest_timestamp,
                    run_id,
                    connection
                )

    logging.info(
        "Incremental load completed for %s: %s records.",
        table_name,
        total_loaded
    )

    return total_loaded
# --------------------------------------------------
# FULL REFRESH FOR TABLES WITHOUT UPDATED_AT
# --------------------------------------------------
@retry_database_operation(max_attempts=3, delay=2)
def load_full_refresh_table(table_name):

    """
    Fully refresh a staging table without dropping
    the existing table or its constraints.
    """

    dataframe = extract_table(table_name)

    with warehouse_engine.begin() as connection:

        connection.execute(
            text(f"TRUNCATE TABLE staging.{table_name}")
        )

        dataframe.to_sql(
            name=table_name,
            con=connection,
            schema="staging",
            if_exists="append",
            index=False,
            chunksize=CHUNK_SIZE
        )

    logging.info(
        "Full refresh completed for %s: %s records.",
        table_name,
        len(dataframe)
    )

    return len(dataframe)
# --------------------------------------------------
# RUN INCREMENTAL ETL PIPELINE
# --------------------------------------------------

def run_incremental_load(run_id, extraction_cutoff):

    """
    Run incremental loading for supported tables
    and full refresh for tables without updated_at.
    """

    total_records = 0

    # Process tables that support incremental loading
    for table_name in INCREMENTAL_TABLES:

        records_loaded = load_incremental_table(
            table_name,
            run_id,
            extraction_cutoff
        )

        total_records += records_loaded

    # Fully refresh tables without updated_at
    for table_name in FULL_LOAD_ONLY_TABLES:

        records_loaded = load_full_refresh_table(
            table_name
        )

        total_records += records_loaded

    logging.info(
        "ETL pipeline completed. Total records processed: %s",
        total_records
    )

    return total_records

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

# --------------------------------------------------
# LOAD DATA USING UPSERT
# --------------------------------------------------

PRIMARY_KEYS = {
    "categories": "category_id",
    "customers": "customer_id",
    "addresses": "address_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id"
}


def upsert_table(dataframe, table_name, connection):
    """
    Insert new records and update existing records
    in a staging table using the table's unique identifier.
    """

    if dataframe.empty:
        logging.info(
            "No new or updated records for staging.%s",
            table_name
        )
        return 0

    primary_key = PRIMARY_KEYS[table_name]

    columns = list(dataframe.columns)

    update_columns = [
        column for column in columns
        if column != primary_key
    ]

    column_names = ", ".join(
        f'"{column}"' for column in columns
    )

    placeholders = ", ".join(
        f":{column}" for column in columns
    )

    update_assignments = ", ".join(
        f'"{column}" = EXCLUDED."{column}"'
        for column in update_columns
    )

    query = text(f"""
        INSERT INTO staging.{table_name} ({column_names})
        VALUES ({placeholders})
        ON CONFLICT ("{primary_key}")
        DO UPDATE SET {update_assignments};
    """)

    # Convert Pandas missing values (NaN and NaT) to Python None
    # so PostgreSQL receives proper NULL values.
    clean_dataframe = dataframe.astype(object).where(
        pd.notna(dataframe),
        None
    )

    records = clean_dataframe.to_dict(orient="records")

    connection.execute(query, records)

    logging.info(
        "Upserted %s records into staging.%s",
        len(dataframe),
        table_name
    )

    return len(dataframe)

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

    extraction_cutoff = get_source_extraction_cutoff()


    # Execute incremental extraction and loading
    records_processed = run_incremental_load(
        run_id,
        extraction_cutoff
    )

    # Mark pipeline execution as successful
    finish_pipeline_run(run_id, records_processed)

    logging.info(
        "INCREMENTAL EXTRACTION AND LOADING PROCESS COMPLETED. "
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
