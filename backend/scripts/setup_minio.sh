#!/usr/bin/env bash
set -euo pipefail

MINIO_ENDPOINT="${MINIO_ENDPOINT:-localhost:9000}"
MINIO_ROOT_USER="${MINIO_ROOT_USER:-minioadmin}"
MINIO_ROOT_PASSWORD="${MINIO_ROOT_PASSWORD:-minioadmin123}"
MINIO_BUCKET="${MINIO_BUCKET:-product-images}"

echo "Setting up MinIO alias..."
docker compose exec minio mc alias set local "http://${MINIO_ENDPOINT}" "${MINIO_ROOT_USER}" "${MINIO_ROOT_PASSWORD}"

echo "Creating bucket '${MINIO_BUCKET}' if it does not exist..."
docker compose exec minio mc mb --ignore-existing "local/${MINIO_BUCKET}"

echo "Setting public read policy on bucket..."
docker compose exec minio mc anonymous set download "local/${MINIO_BUCKET}"

echo "MinIO setup complete."
echo "Console: http://localhost:9001"
echo "API:     http://localhost:9000"
