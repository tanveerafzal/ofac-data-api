"""
Run this once to create all tables in your Neon database.
Usage: python scripts/setup_db.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.db.connection import get_connection

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "app", "db", "schema.sql")

def setup():
    with open(SCHEMA_PATH, "r") as f:
        schema_sql = f.read()

    conn = get_connection()
    cur  = conn.cursor()

    # Split on semicolons and run each statement
    statements = [s.strip() for s in schema_sql.split(";") if s.strip()]
    for stmt in statements:
        try:
            cur.execute(stmt)
        except Exception as e:
            print(f"⚠  Warning on statement:\n{stmt[:80]}...\n   → {e}")

    conn.commit()
    cur.close()
    conn.close()
    print("✅ Database schema created successfully.")

if __name__ == "__main__":
    setup()
