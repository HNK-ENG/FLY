#!/usr/bin/env bash
set -euo pipefail

# Deletes all objects under one or more category prefixes in the S3 bucket
# (e.g. s3://bucket/damen/) and resets image_url back to "" for the matching
# records in backend/data/<category>.json, so the upload script can be
# re-run cleanly afterward.
#
# Usage:
#   ./delete_images.sh <category> [<category> ...]
#   ./delete_images.sh --all
#   ./delete_images.sh --dry-run <category>   # list what would be deleted, delete nothing
#   ./delete_images.sh --yes <category>       # skip the confirmation prompt
#
# <category> must match the basename of an existing backend/data/<category>.json
# file - this is a safety check against typos, since the argument becomes the
# S3 prefix that gets recursively deleted.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
DATA_DIR="$BACKEND_DIR/data"
ENV_FILE="$BACKEND_DIR/.env"

DRY_RUN=false
SKIP_CONFIRM=false
ALL=false
categories=()

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    --yes) SKIP_CONFIRM=true ;;
    --all) ALL=true ;;
    -*) echo "Unknown option: $arg" >&2; exit 1 ;;
    *) categories+=("$arg") ;;
  esac
done

command -v aws >/dev/null 2>&1 || { echo "aws CLI is required. Install it first." >&2; exit 1; }
command -v jq  >/dev/null 2>&1 || { echo "jq is required. Install it first." >&2; exit 1; }
[[ -f "$ENV_FILE" ]] || { echo ".env not found at $ENV_FILE" >&2; exit 1; }

set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

: "${AWS_ACCESS_KEY_ID:?AWS_ACCESS_KEY_ID missing in .env}"
: "${AWS_SECRET_ACCESS_KEY:?AWS_SECRET_ACCESS_KEY missing in .env}"
: "${AWS_STORAGE_BUCKET_NAME:?AWS_STORAGE_BUCKET_NAME missing in .env}"
: "${AWS_S3_REGION_NAME:?AWS_S3_REGION_NAME missing in .env}"

if [[ "$AWS_ACCESS_KEY_ID" == "change-me" || "$AWS_SECRET_ACCESS_KEY" == "change-me" ]]; then
  echo "AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY in .env are still placeholders. Fill them in first." >&2
  exit 1
fi

export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY
export AWS_DEFAULT_REGION="$AWS_S3_REGION_NAME"

shopt -s nullglob
available_categories=()
for f in "$DATA_DIR"/*.json; do
  available_categories+=("$(basename "$f" .json)")
done

if [[ ${#available_categories[@]} -eq 0 ]]; then
  echo "No JSON files found in $DATA_DIR" >&2
  exit 1
fi

if [[ "$ALL" == "true" ]]; then
  categories=("${available_categories[@]}")
fi

if [[ ${#categories[@]} -eq 0 ]]; then
  echo "No category given. Available categories: ${available_categories[*]}" >&2
  echo "Usage: $0 <category> [<category> ...] | --all" >&2
  exit 1
fi

# Validate every requested category has a matching JSON file, and that it's
# not empty/blank - both guard against an accidental prefix that resolves to
# the bucket root.
for category in "${categories[@]}"; do
  if [[ -z "$category" ]]; then
    echo "Refusing to run with an empty category (would target the whole bucket)." >&2
    exit 1
  fi
  match=false
  for known in "${available_categories[@]}"; do
    [[ "$category" == "$known" ]] && match=true && break
  done
  if [[ "$match" != "true" ]]; then
    echo "Unknown category '$category'. Available: ${available_categories[*]}" >&2
    exit 1
  fi
done

for category in "${categories[@]}"; do
  prefix="$category/"
  echo "== $category: s3://$AWS_STORAGE_BUCKET_NAME/$prefix =="

  objects="$(aws s3 ls "s3://$AWS_STORAGE_BUCKET_NAME/$prefix" --recursive || true)"
  if [[ -z "$objects" ]]; then
    echo "  Nothing to delete."
    continue
  fi

  count="$(echo "$objects" | wc -l)"
  echo "$objects" | awk '{print "  " $0}'
  echo "  $count object(s) under this prefix."

  if [[ "$DRY_RUN" == "true" ]]; then
    echo "  --dry-run: not deleting."
    continue
  fi

  if [[ "$SKIP_CONFIRM" != "true" ]]; then
    read -r -p "  Type 'yes' to permanently delete these $count object(s): " reply
    if [[ "$reply" != "yes" ]]; then
      echo "  Skipped."
      continue
    fi
  fi

  aws s3 rm "s3://$AWS_STORAGE_BUCKET_NAME/$prefix" --recursive --only-show-errors

  json_file="$DATA_DIR/$category.json"
  if [[ -f "$json_file" ]]; then
    tmp_file="$(mktemp)"
    jq 'map(.image_url = "")' "$json_file" > "$tmp_file"
    mv "$tmp_file" "$json_file"
    echo "  Deleted from S3 and reset image_url in $json_file"
  fi
done

echo "Done."
