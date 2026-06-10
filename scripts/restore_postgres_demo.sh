#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

DB_USER="${POSTGRES_USER:-uios}"
SOURCE_DB="${POSTGRES_DB:-uios_property}"
RESTORE_DB="${RESTORE_DB:-uios_property_restore_check}"
BACKUP_PATH="${1:-$ROOT_DIR/results/postgres_backups/latest.dump}"

if [[ "$RESTORE_DB" != *_restore_check ]]; then
  echo "REFUSING_UNSAFE_RESTORE_DB $RESTORE_DB"
  exit 2
fi

if [[ "$RESTORE_DB" == "$SOURCE_DB" ]]; then
  echo "REFUSING_SOURCE_DB_RESTORE"
  exit 2
fi

if [[ ! -s "$BACKUP_PATH" ]]; then
  echo "BACKUP_MISSING $BACKUP_PATH"
  exit 2
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "DOCKER_MISSING"
  exit 2
fi

container_id="$(docker compose ps -q postgres)"
if [[ -z "$container_id" ]]; then
  echo "POSTGRES_CONTAINER_MISSING"
  exit 2
fi

docker compose exec -T postgres dropdb -U "$DB_USER" --if-exists "$RESTORE_DB"
docker compose exec -T postgres createdb -U "$DB_USER" "$RESTORE_DB"
docker compose exec -T postgres pg_restore -U "$DB_USER" -d "$RESTORE_DB" --no-owner --no-privileges <"$BACKUP_PATH"

echo "RESTORE_CREATED $RESTORE_DB"

