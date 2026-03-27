import psycopg2
from psycopg2.extras import RealDictCursor
from app.core.config import settings

def get_connection():
    """Return a new database connection. Caller is responsible for closing."""
    return psycopg2.connect(settings.neon_database_url, cursor_factory=RealDictCursor)

def execute(sql: str, params=None, fetch: str = None):
    """
    Utility for one-shot queries.
    fetch: None | 'one' | 'all'
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        if fetch == "one":
            return cur.fetchone()
        if fetch == "all":
            return cur.fetchall()
    finally:
        conn.close()
