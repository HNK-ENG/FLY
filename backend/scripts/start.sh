#!/usr/bin/env bash
set -euo pipefail

echo "Starting FLY backend services..."
docker compose up -d --build

echo "Waiting for database..."
sleep 5

echo "Running migrations..."
docker compose exec backend python manage.py migrate

echo "Seeding sample data (this may take several minutes)..."
docker compose exec backend python manage.py seed_data

echo ""
echo "FLY backend is ready!"
echo "  API:     http://localhost:8000/api/"
echo "  Swagger: http://localhost:8000/api/docs/"
echo "  MinIO:   http://localhost:9001 (minioadmin / minioadmin123)"
