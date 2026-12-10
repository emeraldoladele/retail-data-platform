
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

checks = [
    {
        "table": "order_items",
        "column": "quantity",
        "condition": "quantity <= 0",
        "description": "Zero or negative quantities"
    },
    {
        "table": "order_items",
        "column": "unit_price",
        "condition": "unit_price < 0",
        "description": "Negative order-item prices"
    },
    {
        "table": "order_items",
        "column": "discount_pct",
        "condition": "discount_pct < 0 OR discount_pct > 100",
        "description": "Discount outside 0-100%"
    },
    {
        "table": "products",
        "column": "unit_price",
        "condition": "unit_price < 0",
        "description": "Negative product prices"
    },
    {
        "table": "products",
        "column": "cost_price",
        "condition": "cost_price < 0",
        "description": "Negative product costs"
    },
    {
        "table": "orders",
        "column": "total_amount",
        "condition": "total_amount < 0",
        "description": "Negative order totals"
    },
    {
        "table": "payments",
        "column": "amount",
        "condition": "amount < 0",
        "description": "Negative payment amounts"
    }
]

try:
    with engine.connect() as connection:

        print("\nNUMERIC DATA QUALITY INSPECTION")
        print("=" * 75)

        for check in checks:

            table = check["table"]
            column = check["column"]
            condition = check["condition"]

            query = text(f'''
                SELECT
                    COUNT(*) AS invalid_count,
                    MIN("{column}") AS minimum_value,
                    MAX("{column}") AS maximum_value
                FROM shop."{table}"
                WHERE {condition};
            ''')

            result = connection.execute(query).fetchone()

            print(f"\nTable: {table} | Column: {column}")
            print(f"Check: {check['description']}")
            print(f"Invalid records: {result[0]:,}")
            print(f"Minimum value: {result[1]}")
            print(f"Maximum value: {result[2]}")

except Exception as error:
    print("Inspection failed:", error)

finally:
    engine.dispose()
