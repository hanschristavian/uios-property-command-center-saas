#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

DB_USER="${POSTGRES_USER:-uios}"
DB_NAME="${POSTGRES_DB:-uios_property}"

if ! command -v docker >/dev/null 2>&1; then
  echo "DOCKER_MISSING"
  exit 2
fi

container_id="$(docker compose ps -q postgres)"
if [[ -z "$container_id" ]]; then
  echo "POSTGRES_CONTAINER_MISSING"
  exit 2
fi

docker compose exec -T postgres pg_isready -U "$DB_USER" -d "$DB_NAME" >/dev/null
docker compose exec -T postgres psql -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 -Atc "select 'POSTGRES_SMOKE_OK'"

