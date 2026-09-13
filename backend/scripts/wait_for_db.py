"""
Wait for database to be ready before starting the app.
"""

import os
import sys
import time

from sqlalchemy import create_engine, text

url = os.environ.get("DATABASE_URL")
if not url:
    print("ERROR: DATABASE_URL is not set")
    sys.exit(1)

engine = create_engine(url, pool_pre_ping=True)

for attempt in range(1, 61):
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("  Database is ready.")
        sys.exit(0)
    except Exception as e:
        print(f"  Attempt {attempt}/60: {type(e).__name__}, waiting 2s...")
        time.sleep(2)

print("ERROR: Database not reachable after 120 seconds")
sys.exit(1)
