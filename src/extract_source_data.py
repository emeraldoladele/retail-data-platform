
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
# 10. EXTRACT A COMPLETE TABLE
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
# 11. LOAD A DATAFRAME INTO THE STAGING SCHEMA
# --------------------------------------------------

def load_table(dataframe, table_name):
    """
    Load a DataFrame into a warehouse staging table.
    """

    dataframe.to_sql(
        name=table_name,
        con=warehouse_engine,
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
# 12. EXTRACT AND LOAD ORDER_ITEMS IN CHUNKS
# --------------------------------------------------

def extract_and_load_order_items():
    """
    Extract order_items in batches and load each batch
    into the warehouse staging schema.
    """

    query = text("SELECT * FROM shop.order_items")

    first_chunk = True
    total_rows = 0

    with source_engine.connect() as connection:

        chunks = pd.read_sql_query(
            query,
            connection,
            chunksize=CHUNK_SIZE
        )

        for chunk in chunks:

            if first_chunk:
                load_mode = "replace"
                first_chunk = False
            else:
                load_mode = "append"

            chunk.to_sql(
                name="order_items",
                con=warehouse_engine,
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


# --------------------------------------------------
# 13. EXTRACT AND LOAD ALL SOURCE TABLES
# --------------------------------------------------

def run_full_load():
    """
    Extract all seven source tables and load them
    into the warehouse staging schema.
    """

    for table_name in SOURCE_TABLES:

        logging.info(
            "Starting extraction and loading for %s",
            table_name
        )

        if table_name == "order_items":

            extract_and_load_order_items()

        else:

            dataframe = extract_table(table_name)

            load_table(dataframe, table_name)

        logging.info(
            "Successfully completed %s",
            table_name
        )


# --------------------------------------------------
# 14. MAIN EXECUTION
# --------------------------------------------------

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

    # Run the full extraction and loading process
    run_full_load()

    logging.info(
        "FULL EXTRACTION AND LOADING PROCESS COMPLETED."
    )


except Exception:

    logging.exception(
        "Extraction and loading process failed."
    )

    raise


finally:

    source_engine.dispose()
    warehouse_engine.dispose()
