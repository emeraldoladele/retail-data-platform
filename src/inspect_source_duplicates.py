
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

primary_keys = {
    "addresses": "address_id",
    "categories": "category_id",
    "customers": "customer_id",
    "order_items": "order_item_id",
    "orders": "order_id",
    "payments": "payment_id",
    "products": "product_id"
}

try:
    with engine.connect() as connection:

        print("\nPRIMARY KEY DUPLICATE INSPECTION")
        print("=" * 75)

        for table, key_column in primary_keys.items():

            query = text(f'''
                SELECT
                    "{key_column}",
                    COUNT(*) AS occurrences
                FROM shop."{table}"
                GROUP BY "{key_column}"
                HAVING COUNT(*) > 1
                ORDER BY occurrences DESC;
            ''')

            results = connection.execute(query).fetchall()

            print(f"\nTable: {table} | Identifier: {key_column}")
            print("-" * 75)

            if results:
                for row in results:
                    print(
                        f"ID: {row[0]} | Occurrences: {row[1]}"
                    )
            else:
                print("No duplicate identifiers found.")

except Exception as error:
    print("Inspection failed:", error)

finally:
    engine.dispose()
