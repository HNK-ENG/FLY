#!/usr/bin/env bash
set -euo pipefail

echo "Uploading product images via Django seed command..."
docker compose exec backend python manage.py seed_data

echo "Image upload and product seeding complete."
