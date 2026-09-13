#!/bin/sh
# ==========================================
# Nexora Backend Entrypoint
# ==========================================

set -e

echo "=========================================="
echo "Nexora Backend Startup"
echo "=========================================="

# Wait for database using SQLAlchemy (already installed)
echo "[1/4] Waiting for database..."
python << 'PYEOF'
import os
import sys
import time
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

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
    except OperationalError as e:
        print(f"  Attempt {attempt}/60: not ready, waiting 2s...")
        time.sleep(2)
    except Exception as e:
        print(f"  Attempt {attempt}/60: error: {e}")
        time.sleep(2)

print("ERROR: Database not reachable after 120 seconds")
sys.exit(1)
PYEOF

echo "[2/4] Running database migrations..."
alembic upgrade head

echo "[3/4] Checking if seeding is needed..."
USER_COUNT=$(python << 'PYEOF'
from src.core.database import SessionLocal
from src.models.user import User

db = SessionLocal()
try:
    count = db.query(User).count()
    print(count)
finally:
    db.close()
PYEOF
)

if [ "$USER_COUNT" = "0" ]; then
    echo "  Empty database detected. Seeding..."
    python -m scripts.seed
else
    echo "  Database already seeded (users: $USER_COUNT)."
fi

echo "[4/4] Starting FastAPI server..."
exec "$@"
