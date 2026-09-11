#!/bin/sh
# ==========================================
# Nexora Backend Entrypoint
# Runs migrations, seeds (if needed), then starts the server
# ==========================================

set -e

echo "=========================================="
echo "Nexora Backend Startup"
echo "=========================================="

# Wait for database to be ready
echo "[1/4] Waiting for database..."
until python -c "
import sys
import psycopg2
import os
try:
    url = os.environ.get('DATABASE_URL', '')
    # Parse DATABASE_URL
    parts = url.replace('postgresql://', '').split('@')
    creds = parts[0].split(':')
    hostport = parts[1].split('/')
    host, port = hostport[0].split(':')
    dbname = hostport[1]
    conn = psycopg2.connect(
        host=host, port=port, dbname=dbname,
        user=creds[0], password=creds[1]
    )
    conn.close()
    sys.exit(0)
except Exception:
    sys.exit(1)
" 2>/dev/null; do
    echo "  Database not ready, retrying in 2s..."
    sleep 2
done
echo "  Database is ready."

# Run migrations
echo "[2/4] Running database migrations..."
alembic upgrade head

# Seed if the database has no users
echo "[3/4] Checking if seeding is needed..."
USER_COUNT=$(python -c "
from src.core.database import SessionLocal
from src.models.user import User
db = SessionLocal()
try:
    count = db.query(User).count()
    print(count)
finally:
    db.close()
" 2>/dev/null || echo "0")

if [ "$USER_COUNT" = "0" ]; then
    echo "  Empty database detected. Seeding..."
    python -m scripts.seed
else
    echo "  Database already seeded (users: $USER_COUNT)."
fi

# Start the server
echo "[4/4] Starting FastAPI server..."
exec "$@"
