
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, URL

# Load environment variables
load_dotenv()

# Read warehouse connection details
host = os.getenv("WAREHOUSE_DB_HOST", "localhost")
port = int(os.getenv("WAREHOUSE_DB_PORT", "5432"))
database = os.getenv("WAREHOUSE_DB_NAME", "retail_dw")
username = os.getenv("WAREHOUSE_DB_USER")
password = os.getenv("WAREHOUSE_DB_PASSWORD")

# Check that credentials are available
if not username or not password:
    raise ValueError("Warehouse username or password is missing.")

# Create a safe database connection URL
connection_url = URL.create(
    drivername="postgresql+psycopg2",
    username=username,
    password=password,
    host=host,
    port=port,
    database=database
)

engine = create_engine(connection_url)

# Test connection
try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT current_database();"))
        print("Connected successfully!")
        print("Database:", result.scalar())

except Exception as error:
    print("Database connection failed:", error)

finally:
    engine.dispose()
