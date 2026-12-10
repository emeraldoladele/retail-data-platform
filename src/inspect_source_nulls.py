
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, URL

load_dotenv()

connection_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("SOURCE_DB_USER"),
    password=os.getenv("SOURCE_DB_PASSWORD"),
    host=os.getenv("SOURCE_DB_HOST"),
    port=int(os.getenv("SOURCE_DB_PORT", "5432")),
    database=os.getenv("SOURCE_DB_NAME", "postgres")
)

connect_args = {}
sslmode = os.getenv("SOURCE_DB_SSLMODE")

if sslmode:
    connect_args["sslmode"] = sslmode

engine = create_engine(
    connection_url,
    connect_args=connect_args
)

tables = [
    "addresses",
    "categories",
    "customers",
    "order_items",
    "orders",
    "payments",
    "products"
]

try:
    with engine.connect() as connection:

        print("\nMISSING VALUE INSPECTION")
        print("=" * 75)

        for table in tables:

            column_query = text("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'shop'
                  AND table_name = :table_name
                ORDER BY ordinal_position;
            """)

            columns = connection.execute(
                column_query,
                {"table_name": table}
            ).fetchall()

            print(f"\nTable: {table}")
            print("-" * 75)

            for column_row in columns:

                column = column_row[0]

                null_query = text(
                    f'''
                    SELECT COUNT(*)
                    FROM shop."{table}"
                    WHERE "{column}" IS NULL;
                    '''
                )

                null_count = connection.execute(
                    null_query
                ).scalar()

                if null_count > 0:
                    print(f"{column:<25} {null_count:>10,} missing")

except Exception as error:
    print("Inspection failed:", error)

finally:
    engine.dispose()
