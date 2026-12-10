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

engine = create_engine(connection_url, connect_args=connect_args)

try:
    with engine.connect() as connection:

        print("\nPAYMENT DETAILS FOR THE SEVEN MISMATCHED ORDERS")
        print("=" * 90)

        query = text("""
            SELECT
                o.order_id,
                o.status AS order_status,
                o.total_amount AS recorded_order_total,
                p.payment_id,
                p.payment_method,
                p.payment_status,
                p.amount AS payment_amount
            FROM shop.orders AS o
            LEFT JOIN shop.payments AS p
                ON o.order_id = p.order_id
            WHERE o.order_id IN (200, 400, 600, 800, 1000, 1200, 1400)
            ORDER BY o.order_id, p.payment_id;
        """)

        results = connection.execute(query).fetchall()

        for row in results:
            print(
                f"Order ID: {row.order_id} | "
                f"Order Status: {row.order_status} | "
                f"Recorded Total: {row.recorded_order_total} | "
                f"Payment ID: {row.payment_id} | "
                f"Method: {row.payment_method} | "
                f"Payment Status: {row.payment_status} | "
                f"Payment Amount: {row.payment_amount}"
            )

except Exception as error:
    print("Inspection failed:", error)

finally:
    engine.dispose()