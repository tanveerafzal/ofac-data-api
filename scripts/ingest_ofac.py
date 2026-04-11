"""
Download and ingest the OFAC SDN + Consolidated watchlists into Neon.
Usage: python scripts/ingest_ofac.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from scripts.setup_db import setup
from app.services.ofac_ingest import run_full_ingest

if __name__ == "__main__":
    print("Ensuring database schema exists...")
    setup()
    print("Starting OFAC full ingest...")
    results = run_full_ingest()
    for r in results:
        status = r.get("status")
        source = r.get("list_source")
        count  = r.get("entries_loaded", 0)
        err    = r.get("error", "")
        if status == "success":
            print(f"  ✅ {source}: {count} entries loaded")
        else:
            print(f"  ❌ {source}: FAILED — {err}")
