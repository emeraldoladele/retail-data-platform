
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, URL

# Load environment variables
load_dotenv()

# Read source database connection details
host = os.getenv("SOURCE_DB_HOST")
port = os.getenv("SOURCE_DB_PORT", "5432")
database = os.getenv("SOURCE_DB_NAME", "postgres")
username = os.getenv("SOURCE_DB_USER")
password = os.getenv("SOURCE_DB_PASSWORD")
sslmode = os.getenv("SOURCE_DB_SSLMODE")

# Check that required credentials are available
if not all([host, username, password]):
    raise ValueError("One or more source database credentials are missing.")

# Build a safe connection URL
connection_url = URL.create(
    drivername="postgresql+psycopg2",
    username=username,
    password=password,
    host=host,
    port=int(port),
    database=database
)

# Apply SSL only if an SSL mode has been supplied
connect_args = {}
if sslmode:
    connect_args["sslmode"] = sslmode

engine = create_engine(
    connection_url,
    connect_args=connect_args
)

# Test the source connection using a read-only query
try:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT COUNT(*) FROM shop.customers;")
        )
        customer_count = result.scalar()

        print("Source database connected successfully!")
        print("Database:", database)
        print("Customers found:", customer_count)

except Exception as error:
    print("Source database connection failed:", error)

finally:
    engine.dispose()
