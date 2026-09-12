#!/usr/bin/env bash
set -euo pipefail

# Brings up everything needed to run the FLY backend locally: builds and
# starts the docker compose services, runs migrations, and seeds sample data.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

echo "Starting FLY backend services..."
docker compose up -d --build

echo "Waiting for database..."
sleep 5

echo "Running migrations..."
docker compose exec backend python manage.py migrate

echo "Seeding sample data..."
docker compose exec backend python manage.py seed_data

echo ""
echo "FLY backend is ready!"
echo "  API:     http://localhost:8000/api/"
echo "  Swagger: http://localhost:8000/api/docs/"
