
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

relationships = [
    {
        "child_table": "addresses",
        "child_column": "customer_id",
        "parent_table": "customers",
        "parent_column": "customer_id"
    },
    {
        "child_table": "orders",
        "child_column": "customer_id",
        "parent_table": "customers",
        "parent_column": "customer_id"
    },
    {
        "child_table": "orders",
        "child_column": "shipping_address_id",
        "parent_table": "addresses",
        "parent_column": "address_id"
    },
    {
        "child_table": "products",
        "child_column": "category_id",
        "parent_table": "categories",
        "parent_column": "category_id"
    },
    {
        "child_table": "order_items",
        "child_column": "order_id",
        "parent_table": "orders",
        "parent_column": "order_id"
    },
    {
        "child_table": "order_items",
        "child_column": "product_id",
        "parent_table": "products",
        "parent_column": "product_id"
    },
    {
        "child_table": "payments",
        "child_column": "order_id",
        "parent_table": "orders",
        "parent_column": "order_id"
    }
]

try:
    with engine.connect() as connection:

        print("\nREFERENTIAL INTEGRITY INSPECTION")
        print("=" * 80)

        for relationship in relationships:

            child = relationship["child_table"]
            child_column = relationship["child_column"]
            parent = relationship["parent_table"]
            parent_column = relationship["parent_column"]

            query = text(f'''
                SELECT COUNT(*)
                FROM shop."{child}" AS child
                LEFT JOIN shop."{parent}" AS parent
                    ON child."{child_column}" = parent."{parent_column}"
                WHERE child."{child_column}" IS NOT NULL
                  AND parent."{parent_column}" IS NULL;
            ''')

            orphan_count = connection.execute(query).scalar()

            print(
                f"\n{child}.{child_column} -> "
                f"{parent}.{parent_column}"
            )

            if orphan_count == 0:
                print("No orphan records found.")
            else:
                print(f"Orphan records found: {orphan_count:,}")

except Exception as error:
    print("Inspection failed:", error)

finally:
    engine.dispose()
