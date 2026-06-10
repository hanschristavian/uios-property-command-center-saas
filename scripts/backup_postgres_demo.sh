#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

DB_USER="${POSTGRES_USER:-uios}"
DB_NAME="${POSTGRES_DB:-uios_property}"
BACKUP_DIR="$ROOT_DIR/results/postgres_backups"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP_PATH="$BACKUP_DIR/demo_${STAMP}.dump"
LATEST_PATH="$BACKUP_DIR/latest.dump"

if ! command -v docker >/dev/null 2>&1; then
  echo "DOCKER_MISSING"
  exit 2
fi

container_id="$(docker compose ps -q postgres)"
if [[ -z "$container_id" ]]; then
  echo "POSTGRES_CONTAINER_MISSING"
  exit 2
fi

mkdir -p "$BACKUP_DIR"
docker compose exec -T postgres pg_dump -U "$DB_USER" -d "$DB_NAME" -Fc >"$BACKUP_PATH"
cp "$BACKUP_PATH" "$LATEST_PATH"

cat >"$BACKUP_DIR/latest.json" <<JSON
{
  "generated_at": "$STAMP",
  "database": "$DB_NAME",
  "backup_path": "$BACKUP_PATH",
  "latest_path": "$LATEST_PATH"
}
JSON

echo "BACKUP_CREATED $BACKUP_PATH"

