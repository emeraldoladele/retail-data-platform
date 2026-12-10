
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

try:
    with engine.connect() as connection:

        print("\nNEGATIVE ORDER ITEM QUANTITIES")
        print("=" * 85)

        query = text("""
            SELECT
                oi.order_item_id,
                oi.order_id,
                oi.product_id,
                p.product_name,
                oi.quantity,
                oi.unit_price,
                oi.discount_pct,
                o.status AS order_status,
                o.total_amount AS order_total
            FROM shop.order_items AS oi
            LEFT JOIN shop.products AS p
                ON oi.product_id = p.product_id
            LEFT JOIN shop.orders AS o
                ON oi.order_id = o.order_id
            WHERE oi.quantity < 0
            ORDER BY oi.order_item_id;
        """)

        results = connection.execute(query).fetchall()

        for row in results:
            print(row)

        print("\nNEGATIVE ORDER TOTAL")
        print("=" * 85)

        query = text("""
            SELECT
                o.order_id,
                o.customer_id,
                o.order_date,
                o.status,
                o.total_amount,
                COUNT(p.payment_id) AS payment_count,
                COALESCE(SUM(p.amount), 0) AS total_payment_amount
            FROM shop.orders AS o
            LEFT JOIN shop.payments AS p
                ON o.order_id = p.order_id
            WHERE o.total_amount < 0
            GROUP BY
                o.order_id,
                o.customer_id,
                o.order_date,
                o.status,
                o.total_amount;
        """)

        results = connection.execute(query).fetchall()

        for row in results:
            print(row)

except Exception as error:
    print("Inspection failed:", error)

finally:
    engine.dispose()
