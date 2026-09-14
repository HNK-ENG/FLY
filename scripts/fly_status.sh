#!/usr/bin/env bash
set -euo pipefail

# Checks that all docker compose services are running properly. If any
# service is not running (e.g. stuck restarting or exited), prints its
# recent logs right here, so problems can be seen immediately without
# logging into the server and checking manually.
#
# Usage:
#   ./fly_status.sh                                                    # local dev
#   ./fly_status.sh -f docker-compose.yml -f docker-compose.prod.yml   # prod

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

echo "Service status:"
docker compose "$@" ps -a

UNHEALTHY=$(docker compose "$@" ps -a --format '{{.Service}} {{.State}}' | grep -v " running" || true)

if [ -n "$UNHEALTHY" ]; then
  echo ""
  echo "These services are NOT running properly:"
  echo "$UNHEALTHY"

  while read -r service state; do
    [ -z "$service" ] && continue
    echo ""
    echo "----- Logs for '$service' (last 100 lines) -----"
    docker compose "$@" logs --tail=100 "$service"
  done <<< "$UNHEALTHY"

  exit 1
fi

echo ""
echo "All services are running fine."
