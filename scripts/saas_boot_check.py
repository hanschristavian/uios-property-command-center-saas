#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from saas_runtime_health_check import (
    REQUIRED_ROUTES,
    ROOT,
    VENV_PYTHON,
    check_db,
    forbidden_route_findings,
    get_route_paths,
    scan_obvious_secrets,
    scan_old_uios_dependencies,
)


REQUIRED_FILES = [
    "AGENTS.md",
    "README.md",
    ".env.example",
    "apps/api/pyproject.toml",
    "apps/web/package.json",
    "packages/property_core/pyproject.toml",
]

REQUIRED_DIRS = [
    "apps/api",
    "apps/web",
    "packages/property_core",
]

REQUIRED_DOCS = [
    "docs/CURRENT_MVP_STATUS.md",
    "docs/READINESS_VERDICT_POLICY.md",
    "docs/SLICE_8_READINESS_REPORT.md",
    "docs/12_OPERATIONS_RUNBOOK.md",
    "docs/10_ROADMAP_AND_CODEX_SLICES.md",
    "docs/audits/UIOS_CORE_PORT_MAP.md",
    "docs/audits/UIOS_AGENT_WORKFLOW_PARITY_AUDIT.md",
]


def _env() -> dict[str, str]:
    import os

    env = os.environ.copy()
    pythonpath = f"{ROOT / 'packages' / 'property_core'}:{ROOT / 'apps' / 'api'}"
    env["PYTHONPATH"] = pythonpath if not env.get("PYTHONPATH") else f"{pythonpath}:{env['PYTHONPATH']}"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run_venv_python(code: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(VENV_PYTHON), "-c", code],
        cwd=ROOT,
        env=_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def _status(checks: dict[str, dict[str, str]], key: str, status: str, note: str) -> None:
    checks[key] = {"status": status, "note": note}


def collect_boot_health(*, require_db: bool = False, require_docker: bool = False, strict: bool = False) -> dict[str, Any]:
    checks: dict[str, dict[str, str]] = {}

    _status(
        checks,
        "repo_root",
        "PASS" if Path.cwd().resolve() == ROOT else "FAIL",
        str(ROOT) if Path.cwd().resolve() == ROOT else f"run from repo root: {ROOT}",
    )

    for path in REQUIRED_FILES:
        target = ROOT / path
        _status(checks, f"file:{path}", "PASS" if target.is_file() else "FAIL", "present" if target.is_file() else "missing")

    for path in REQUIRED_DIRS:
        target = ROOT / path
        _status(checks, f"dir:{path}", "PASS" if target.is_dir() else "FAIL", "present" if target.is_dir() else "missing")

    for path in REQUIRED_DOCS:
        target = ROOT / path
        _status(checks, f"doc:{path}", "PASS" if target.is_file() and target.stat().st_size > 0 else "FAIL", "present" if target.is_file() and target.stat().st_size > 0 else "missing or empty")

    venv_dir = ROOT / ".venv"
    _status(checks, "venv", "PASS" if venv_dir.is_dir() else "VENV_MISSING", str(venv_dir))
    _status(checks, "venv_python", "PASS" if VENV_PYTHON.is_file() else "VENV_PYTHON_MISSING", str(VENV_PYTHON))

    if VENV_PYTHON.is_file():
        api_import = _run_venv_python("from app.main import app; print(len(app.routes))")
        _status(checks, "api_import", "PASS" if api_import.returncode == 0 else "FAIL", "app imports using .venv python" if api_import.returncode == 0 else (api_import.stderr or api_import.stdout).strip())
        prop_import = _run_venv_python("import property_core; print(property_core.__name__)")
        _status(checks, "property_core_import", "PASS" if prop_import.returncode == 0 else "FAIL", "property_core imports using .venv python" if prop_import.returncode == 0 else (prop_import.stderr or prop_import.stdout).strip())
    else:
        _status(checks, "api_import", "FAIL", "VENV_PYTHON_MISSING")
        _status(checks, "property_core_import", "FAIL", "VENV_PYTHON_MISSING")

    migration_files = sorted((ROOT / "apps" / "api" / "app" / "db" / "migrations" / "versions").glob("*.py"))
    migration_files = [path for path in migration_files if path.name != "__init__.py"]
    _status(checks, "migration_files", "PASS" if migration_files else "FAIL", f"{len(migration_files)} migration files" if migration_files else "migration files missing")

    route_paths, route_error = get_route_paths() if VENV_PYTHON.is_file() else ([], "VENV_PYTHON_MISSING")
    if route_error:
        _status(checks, "route_registry", "FAIL", route_error)
        _status(checks, "forbidden_routes", "FAIL", "route registry unavailable")
    else:
        missing = sorted(REQUIRED_ROUTES - set(route_paths))
        forbidden = forbidden_route_findings(route_paths)
        _status(checks, "required_routes", "PASS" if not missing else "FAIL", "all required routes registered" if not missing else f"missing routes: {missing}")
        _status(checks, "forbidden_routes", "PASS" if not forbidden else "FAIL", "no outbound-looking route paths" if not forbidden else f"forbidden routes: {forbidden}")

    old_uios_findings = scan_old_uios_dependencies(ROOT)
    _status(checks, "old_uios_dependency_scan", "PASS" if not old_uios_findings else "FAIL", "no old UIOS runtime dependency in apps/packages" if not old_uios_findings else f"findings: {old_uios_findings[:5]}")

    secret_findings = scan_obvious_secrets(ROOT)
    _status(checks, "secret_scan", "PASS" if not secret_findings else "FAIL", "no obvious real secrets" if not secret_findings else f"findings: {secret_findings[:5]}")

    docker_path = shutil.which("docker")
    _status(checks, "docker", "DOCKER_AVAILABLE" if docker_path else ("FAIL" if require_docker else "DOCKER_MISSING"), docker_path or "Docker command not found")

    if VENV_PYTHON.is_file():
        db_status, db_note = check_db()
        _status(checks, "database", "FAIL" if require_db and db_status != "DB_VERIFIED" else db_status, db_note)
    else:
        _status(checks, "database", "FAIL" if require_db else "DB_UNAVAILABLE", "VENV_PYTHON_MISSING")

    fail_count = sum(1 for item in checks.values() if item["status"] == "FAIL")
    warning_statuses = {"WARN", "DB_UNAVAILABLE", "DOCKER_MISSING", "VENV_MISSING", "VENV_PYTHON_MISSING"}
    warn_count = sum(1 for item in checks.values() if item["status"] in warning_statuses)
    verdict = "FAIL" if fail_count else ("PASS_WITH_ENV_WARNINGS" if warn_count else "PASS")
    if strict and fail_count:
        verdict = "FAIL"

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "script": "saas_boot_check",
        "strict": strict,
        "require_db": require_db,
        "require_docker": require_docker,
        "checks": checks,
        "summary": {"fail_count": fail_count, "warn_count": warn_count},
        "verdict": verdict,
    }


def print_human(payload: dict[str, Any]) -> None:
    print("UIOS Property Command Center SaaS boot check")
    for key, item in payload["checks"].items():
        print(f"{item['status']}: {key} - {item['note']}")
    print(f"verdict={payload['verdict']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SaaS-native boot check")
    parser.add_argument("--json", action="store_true", help="print JSON output")
    parser.add_argument("--strict", action="store_true", help="fail on required code/docs/safety check failure")
    parser.add_argument("--require-db", action="store_true", help="fail if DB is unavailable")
    parser.add_argument("--require-docker", action="store_true", help="fail if Docker is unavailable")
    parser.add_argument("--output", default=None, help="write JSON report to this path")
    args = parser.parse_args(argv)

    payload = collect_boot_health(require_db=args.require_db, require_docker=args.require_docker, strict=args.strict)
    if args.output:
        output = Path(args.output)
        if not output.is_absolute():
            output = ROOT / output
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print_human(payload)

    return 1 if payload["verdict"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
