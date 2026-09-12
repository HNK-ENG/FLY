#!/usr/bin/env bash
set -euo pipefail

# Stops and removes this project's running docker compose containers
# (scoped to backend/docker-compose.yml only - not a blanket "kill every
# container on the machine"). Database/media volumes are left in place
# unless you pass through --volumes.
#
# Usage:
#   ./fly_stop.sh              # stop + remove containers, keep volumes
#   ./fly_stop.sh --volumes    # also wipe the postgres_data volume

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$BACKEND_DIR"

echo "Stopping and removing FLY containers..."
docker compose down "$@"

echo "Done."
