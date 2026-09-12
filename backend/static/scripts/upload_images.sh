#!/usr/bin/env bash
set -euo pipefail

# Uploads product images to S3 and writes the resulting public URL back into
# the matching JSON file under backend/data/.
#
# For each backend/data/<category>.json, images are read from
# backend/static/<category>/ (searched recursively, so nested folders like
# static/herren/jeans/ work the same as a flat static/damen/ folder).
# Images are sorted by path and paired with JSON records in order; only as
# many images as there are records are uploaded. Each upload gets a random
# UUID as its S3 key (category/<uuid>.<ext>) rather than reusing the source
# filename, so re-running never collides with or silently overwrites an
# earlier upload. Records that already have a non-empty image_url are
# skipped unless --force is passed (an old --force'd upload's object is left
# behind in S3 under its previous UUID - run delete_images.sh first if you
# want a clean re-upload for a category).
#
# Usage:
#   ./upload_images.sh [--force]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
DATA_DIR="$BACKEND_DIR/data"
STATIC_DIR="$BACKEND_DIR/static"
ENV_FILE="$BACKEND_DIR/.env"

FORCE=false
if [[ "${1:-}" == "--force" ]]; then
  FORCE=true
fi

command -v aws >/dev/null 2>&1 || { echo "aws CLI is required. Install it first (https://docs.aws.amazon.com/cli/)." >&2; exit 1; }
command -v jq  >/dev/null 2>&1 || { echo "jq is required. Install it first (e.g. 'sudo apt install jq')." >&2; exit 1; }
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

build_public_url() {
  local key="$1"
  if [[ -n "${AWS_S3_PUBLIC_URL:-}" ]]; then
    echo "${AWS_S3_PUBLIC_URL%/}/$key"
  else
    echo "https://${AWS_STORAGE_BUCKET_NAME}.s3.${AWS_S3_REGION_NAME}.amazonaws.com/$key"
  fi
}

content_type_for() {
  case "${1##*.}" in
    png) echo "image/png" ;;
    jpg|jpeg) echo "image/jpeg" ;;
    webp) echo "image/webp" ;;
    *) echo "application/octet-stream" ;;
  esac
}

generate_uuid() {
  if command -v uuidgen >/dev/null 2>&1; then
    uuidgen | tr '[:upper:]' '[:lower:]'
  elif [[ -r /proc/sys/kernel/random/uuid ]]; then
    cat /proc/sys/kernel/random/uuid
  else
    python3 -c 'import uuid; print(uuid.uuid4())'
  fi
}

shopt -s nullglob
json_files=("$DATA_DIR"/*.json)
if [[ ${#json_files[@]} -eq 0 ]]; then
  echo "No JSON files found in $DATA_DIR" >&2
  exit 1
fi

for json_file in "${json_files[@]}"; do
  category="$(basename "$json_file" .json)"
  image_dir="$STATIC_DIR/$category"

  if [[ ! -d "$image_dir" ]]; then
    echo "Skipping $category: no image folder at $image_dir" >&2
    continue
  fi

  record_count="$(jq 'length' "$json_file")"
  mapfile -t images < <(find "$image_dir" -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.webp' \) | sort)

  echo "== $category: $record_count record(s), ${#images[@]} image(s) available =="

  upload_count=$(( record_count < ${#images[@]} ? record_count : ${#images[@]} ))
  if (( upload_count < record_count )); then
    echo "  WARNING: only ${#images[@]} image(s) for $record_count record(s); remaining records keep an empty image_url." >&2
  fi

  tmp_file="$(mktemp)"
  cp "$json_file" "$tmp_file"

  for (( i=0; i<upload_count; i++ )); do
    existing_url="$(jq -r ".[$i].image_url" "$tmp_file")"
    if [[ -n "$existing_url" && "$existing_url" != "null" && "$FORCE" != "true" ]]; then
      echo "  [$((i+1))/$record_count] already has an image_url, skipping (use --force to re-upload)"
      continue
    fi

    src="${images[$i]}"
    filename="$(basename "$src")"
    extension="${filename##*.}"
    key="$category/$(generate_uuid).$extension"
    ctype="$(content_type_for "$filename")"

    echo "  [$((i+1))/$record_count] uploading $src -> s3://$AWS_STORAGE_BUCKET_NAME/$key"
    aws s3 cp "$src" "s3://$AWS_STORAGE_BUCKET_NAME/$key" --content-type "$ctype" --only-show-errors

    url="$(build_public_url "$key")"
    jq --arg url "$url" ".[$i].image_url = \$url" "$tmp_file" > "$tmp_file.next"
    mv "$tmp_file.next" "$tmp_file"
  done

  mv "$tmp_file" "$json_file"
  echo "  Updated $json_file"
done

echo "Done."
