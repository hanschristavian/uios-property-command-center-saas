#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

DB_USER="${POSTGRES_USER:-uios}"
SOURCE_DB="${POSTGRES_DB:-uios_property}"
RESTORE_DB="${RESTORE_DB:-uios_property_restore_check}"
RESULTS_DIR="$ROOT_DIR/results/postgres_backups"
REPORT="$RESULTS_DIR/restore_verify_latest.json"

if [[ "$RESTORE_DB" != *_restore_check ]]; then
  echo "REFUSING_UNSAFE_RESTORE_DB $RESTORE_DB"
  exit 2
fi

tables=(
  organizations
  branches
  users
  contacts
  leads
  listings
  buyer_requests
  messages
  approvals
  sold_comps
  import_jobs
  import_files
  import_rows
)

if ! command -v docker >/dev/null 2>&1; then
  echo "DOCKER_MISSING"
  exit 2
fi

mkdir -p "$RESULTS_DIR"
{
  echo "{"
  echo "  \"source_db\": \"$SOURCE_DB\","
  echo "  \"restore_db\": \"$RESTORE_DB\","
  echo "  \"tables\": {"
} >"$REPORT"

first=1
for table in "${tables[@]}"; do
  source_count="$(docker compose exec -T postgres psql -U "$DB_USER" -d "$SOURCE_DB" -v ON_ERROR_STOP=1 -Atc "select count(*) from ${table}")"
  restore_count="$(docker compose exec -T postgres psql -U "$DB_USER" -d "$RESTORE_DB" -v ON_ERROR_STOP=1 -Atc "select count(*) from ${table}")"
  if [[ "$source_count" != "$restore_count" ]]; then
    echo "COUNT_MISMATCH $table source=$source_count restore=$restore_count"
    exit 1
  fi
  if [[ "$first" -eq 0 ]]; then
    echo "," >>"$REPORT"
  fi
  first=0
  printf '    "%s": {"source": %s, "restore": %s}' "$table" "$source_count" "$restore_count" >>"$REPORT"
done

{
  echo ""
  echo "  },"
  echo "  \"status\": \"RESTORE_VERIFIED\""
  echo "}"
} >>"$REPORT"

echo "RESTORE_VERIFIED $REPORT"

