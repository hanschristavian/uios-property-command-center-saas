#!/usr/bin/env bash
set -euo pipefail

if ! command -v docker >/dev/null 2>&1; then
  echo "blocked: docker is not installed; cannot reset local Postgres volume"
  exit 2
fi

docker compose down -v
docker compose up -d postgres redis
echo "local database services restarted; run Alembic migrations inside the API environment before use"

