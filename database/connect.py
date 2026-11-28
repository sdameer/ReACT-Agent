import os
import psycopg2
from contextlib import contextmanager
from dotenv import load_dotenv
from psycopg2.pool import ThreadedConnectionPool

load_dotenv()

# We manage the connection pool lazily so that importing database modules
# (e.g. during pytest runs, migrations, or CI) does not crash if PostgreSQL
# is not immediately online at import time.
db_pool = None


def get_pool():
    """Initializes or returns the active ThreadedConnectionPool."""
    global db_pool
    if db_pool is None:
        db_pool = ThreadedConnectionPool(
            minconn=1,
            maxconn=10,
            dbname=os.getenv("DB_NAME"),
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD")
        )
    return db_pool


@contextmanager
def get_db_connection():
    """
    Context manager that borrows a PostgreSQL connection from the pool,
    commits on successful completion, rolls back on error, and safely
    returns the connection back to the pool.
    """
    pool = get_pool()
    conn = pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        pool.putconn(conn)


def close_db_pool():
    """Gracefully flushes and closes all connections in the pool on server shutdown."""
    global db_pool
    if db_pool:
        db_pool.closeall()
        db_pool = None
        print("Database connection pool closed.")
