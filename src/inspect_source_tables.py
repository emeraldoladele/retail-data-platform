
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, URL

# Load environment variables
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

# Create database engine
engine = create_engine(
    connection_url,
    connect_args=connect_args
)

# The seven source tables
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

        # PART 1: Count records in each source table
        print("\nSOURCE TABLE RECORD COUNTS")
        print("=" * 50)

        for table in tables:
            query = text(f'SELECT COUNT(*) FROM shop."{table}"')
            count = connection.execute(query).scalar()

            print(f"{table:<20} {count:>12,}")

        # PART 2: Inspect declared database constraints
        print("\nDECLARED DATABASE CONSTRAINTS")
        print("=" * 75)

        query = text("""
            SELECT
                table_name,
                constraint_name,
                constraint_type
            FROM information_schema.table_constraints
            WHERE table_schema = 'shop'
            ORDER BY table_name, constraint_type;
        """)

        results = connection.execute(query).fetchall()

        if results:
            for row in results:
                print(
                    f"Table: {row.table_name:<15} "
                    f"Constraint: {row.constraint_name:<30} "
                    f"Type: {row.constraint_type}"
                )
        else:
            print("No declared constraints were found in the shop schema.")

except Exception as error:
    print("Inspection failed:", error)

finally:
    engine.dispose()
