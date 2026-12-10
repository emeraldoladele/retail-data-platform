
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

columns_to_inspect = {
    "orders": ["status"],
    "payments": ["payment_method", "payment_status"],
    "addresses": ["address_type"],
    "customers": ["is_active"],
    "products": ["is_active"]
}

try:
    with engine.connect() as connection:

        print("\nDISTINCT VALUES IN SELECTED COLUMNS")
        print("=" * 65)

        for table, columns in columns_to_inspect.items():

            for column in columns:

                query = text(
                    f'''
                    SELECT
                        "{column}",
                        COUNT(*) AS record_count
                    FROM shop."{table}"
                    GROUP BY "{column}"
                    ORDER BY "{column}";
                    '''
                )

                results = connection.execute(query).fetchall()

                print(f"\nTable: {table} | Column: {column}")
                print("-" * 65)

                for row in results:
                    print(
                        f"{str(row[0]):<25} {row[1]:>10,}"
                    )

except Exception as error:
    print("Inspection failed:", error)

finally:
    engine.dispose()
