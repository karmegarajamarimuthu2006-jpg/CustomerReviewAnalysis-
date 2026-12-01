import os
from urllib.parse import quote_plus
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

load_dotenv()


def get_db_url() -> str:
    """Build the MySQL SQLAlchemy connection URL from environment variables."""
    host = os.getenv("MYSQL_HOST", "localhost")
    port = os.getenv("MYSQL_PORT", "3306")
    user = quote_plus(os.getenv("MYSQL_USER", "root"))
    password = quote_plus(os.getenv("MYSQL_PASSWORD", ""))
    database = os.getenv("MYSQL_DATABASE", "customer_review_db")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"


def get_engine() -> Engine:
    """Return a SQLAlchemy engine for MySQL."""
    return create_engine(get_db_url(), pool_pre_ping=True)


def test_connection() -> tuple[bool, str]:
    """Check if MySQL is reachable with the current .env credentials."""
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "Connected to MySQL successfully!"
    except Exception as e:
        return False, f"MySQL connection failed: {e}"