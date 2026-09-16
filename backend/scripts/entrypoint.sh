#!/bin/sh
# ==========================================
# Nexora Backend Entrypoint
# ==========================================

set -e

echo "=========================================="
echo "Nexora Backend Startup"
echo "=========================================="

# Wait for database
echo "[1/4] Waiting for database..."
python -m scripts.wait_for_db

# Run migrations
echo "[2/4] Running database migrations..."
alembic upgrade head

# Seed if needed
echo "[3/4] Checking if seeding is needed..."
USER_COUNT=$(python -m scripts.check_seed 2>/dev/null || echo "0")

if [ "$USER_COUNT" = "0" ]; then
    echo "  Empty database detected. Seeding..."
    python -m scripts.seed
else
    echo "  Database already seeded (users: $USER_COUNT)."
fi

# Start server
echo "[4/4] Starting FastAPI server..."
exec "$@"
