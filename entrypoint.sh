#!/bin/sh
# Runs on every container start. Alembic is idempotent -- if the DB is
# already at the latest revision this is a fast no-op, so it's safe to
# run unconditionally rather than requiring a separate manual step.
set -e

echo "Applying database migrations..."
alembic upgrade head

echo "Starting LoyaltyFlow API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
