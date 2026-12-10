import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, URL

load_dotenv()

# Read source database credentials
connection_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("SOURCE_DB_USER"),
    password=os.getenv("SOURCE_DB_PASSWORD"),
    host=os.getenv("SOURCE_DB_HOST"),
    port=int(os.getenv("SOURCE_DB_PORT", "5432")),
    database=os.getenv("SOURCE_DB_NAME", "postgres")
)

# Apply SSL if specified in .env
connect_args = {}
sslmode = os.getenv("SOURCE_DB_SSLMODE")

if sslmode:
    connect_args["sslmode"] = sslmode

engine = create_engine(
    connection_url,
    connect_args=connect_args
)

query = text("""
    SELECT
        table_name,
        column_name,
        data_type,
        is_nullable
    FROM information_schema.columns
    WHERE table_schema = 'shop'
    ORDER BY table_name, ordinal_position;
""")

try:
    with engine.connect() as connection:
        results = connection.execute(query)

        print("\nSOURCE DATABASE SCHEMA")
        print("=" * 75)

        for row in results:
            print(
                f"Table: {row.table_name:<15} "
                f"Column: {row.column_name:<25} "
                f"Type: {row.data_type:<20} "
                f"Nullable: {row.is_nullable}"
            )

except Exception as error:
    print("Schema inspection failed:", error)

finally:
    engine.dispose()