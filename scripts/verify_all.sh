#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

./scripts/dev_boot_check.sh
make test

if command -v docker >/dev/null 2>&1; then
  docker compose config >/tmp/uios_property_compose_config.txt
  echo "docker compose config: OK"
else
  echo "docker compose config: SKIPPED because docker is not installed"
fi

echo "verification completed"

