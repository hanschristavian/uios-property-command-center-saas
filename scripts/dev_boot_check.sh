#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
PYTHON_BIN="python3"
if [[ -x "$ROOT_DIR/.venv/bin/python" ]]; then
  PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
fi

echo "UIOS Property Command Center SaaS boot check"
echo "root=$ROOT_DIR"

required_paths=(
  "AGENTS.md"
  "README.md"
  ".env.example"
  "docker-compose.yml"
  "apps/api/app/main.py"
  "apps/web/package.json"
  "packages/property_core/property_core/budget_parser.py"
  "docs/00_START_HERE.md"
)

missing=0
for path in "${required_paths[@]}"; do
  if [[ ! -e "$path" ]]; then
    echo "MISSING $path"
    missing=1
  else
    echo "OK $path"
  fi
done

"$PYTHON_BIN" - <<'PY'
import importlib.util
mods = ["fastapi", "sqlalchemy", "alembic", "pytest"]
for name in mods:
    status = "installed" if importlib.util.find_spec(name) else "missing"
    print(f"dependency {name}: {status}")
PY
echo "python=$PYTHON_BIN"

if command -v docker >/dev/null 2>&1; then
  echo "dependency docker: installed"
else
  echo "dependency docker: missing (Docker Compose dev stack cannot run until Docker is installed)"
fi

if command -v npm >/dev/null 2>&1; then
  echo "dependency npm: installed"
else
  echo "dependency npm: missing"
fi

if [[ "$missing" -ne 0 ]]; then
  echo "boot check failed: required files are missing"
  exit 1
fi

echo "boot check completed"
