#!/bin/bash
set -e

echo "=== HireDesk Backend Starting ==="

# Run seed (creates tables + inserts demo data if not present)
echo "Running database seed..."
python -m app.db.seed

# Start uvicorn on the port Render provides (default 8000)
echo "Starting uvicorn on port ${PORT:-8000}..."
exec uvicorn server:app --host 0.0.0.0 --port "${PORT:-8000}"
