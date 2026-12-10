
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

order_ids = [300, 600, 900, 1200, 1500]

try:
    with engine.connect() as connection:

        print("\nAFFECTED ORDER ITEMS AND PAYMENTS")
        print("=" * 90)

        for order_id in order_ids:

            print(f"\nORDER ID: {order_id}")
            print("-" * 90)

            item_query = text("""
                SELECT
                    order_item_id,
                    product_id,
                    quantity,
                    unit_price,
                    discount_pct,
                    quantity * unit_price *
                    (1 - discount_pct / 100) AS line_amount
                FROM shop.order_items
                WHERE order_id = :order_id;
            """)

            items = connection.execute(
                item_query,
                {"order_id": order_id}
            ).fetchall()

            print("ORDER ITEMS:")
            for item in items:
                print(item)

            payment_query = text("""
                SELECT
                    payment_id,
                    payment_method,
                    payment_status,
                    amount,
                    transaction_ref,
                    paid_at
                FROM shop.payments
                WHERE order_id = :order_id;
            """)

            payments = connection.execute(
                payment_query,
                {"order_id": order_id}
            ).fetchall()

            print("PAYMENTS:")

            if payments:
                for payment in payments:
                    print(payment)
            else:
                print("No payment records found.")

except Exception as error:
    print("Inspection failed:", error)

finally:
    engine.dispose()
