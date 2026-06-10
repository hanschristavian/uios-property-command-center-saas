#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
VENV_PYTHON = ROOT / ".venv" / "bin" / "python"
RESULTS_DIR = ROOT / "results" / "health"

REQUIRED_ROUTES = {
    "/health",
    "/version",
    "/agent/actions/today",
    "/search/listings",
    "/search/listings/full",
    "/search/buyer-requests",
    "/imports",
    "/deal-radar",
    "/analytics/branch",
    "/analytics/hq",
    "/waba/webhook/dev-ingest",
    "/conversations/{conversation_id}/draft-reply",
    "/approvals/{approval_id}/approve",
    "/approvals/{approval_id}/reject",
}

FORBIDDEN_ROUTE_TOKENS = {
    "/send",
    "/waba/send",
    "/waba-manual-send",
    "/messages/send",
    "/meta/send",
    "/auto-reply",
}

EXCLUDED_SCAN_PARTS = {
    ".git",
    ".venv",
    "node_modules",
    ".next",
    "__pycache__",
    ".pytest_cache",
}


def _env() -> dict[str, str]:
    env = os.environ.copy()
    pythonpath = f"{ROOT / 'packages' / 'property_core'}:{ROOT / 'apps' / 'api'}"
    env["PYTHONPATH"] = pythonpath if not env.get("PYTHONPATH") else f"{pythonpath}:{env['PYTHONPATH']}"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run_python(code: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(VENV_PYTHON), "-c", code],
        cwd=ROOT,
        env=_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def _run_unittest(module: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(VENV_PYTHON), "-m", "unittest", module, "-v"],
        cwd=ROOT,
        env=_env(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def forbidden_route_findings(paths: list[str] | set[str]) -> list[str]:
    findings: list[str] = []
    for path in sorted(paths):
        lowered = path.lower()
        if any(token in lowered for token in FORBIDDEN_ROUTE_TOKENS):
            findings.append(path)
    return findings


def scan_old_uios_dependencies(root: Path = ROOT) -> list[str]:
    findings: list[str] = []
    for base in (root / "apps", root / "packages"):
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if any(part in EXCLUDED_SCAN_PARTS for part in path.parts):
                continue
            try:
                if path.stat().st_size > 2_000_000:
                    continue
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if "/Users/hanschristavian/unified-income-os" in text or "unified-income-os" in text:
                findings.append(str(path.relative_to(root)))
    return findings


def scan_obvious_secrets(root: Path = ROOT) -> list[str]:
    patterns = [
        ("OPENAI_API_KEY", re.compile(r"OPENAI_API_KEY\s*=\s*sk-[A-Za-z0-9_-]{20,}")),
        ("ANTHROPIC_API_KEY", re.compile(r"ANTHROPIC_API_KEY\s*=\s*sk-ant-[A-Za-z0-9_-]{20,}")),
        ("META_ACCESS_TOKEN", re.compile(r"META_ACCESS_TOKEN\s*=\s*(?!changeme|example|placeholder|dummy|test)[A-Za-z0-9._-]{20,}", re.I)),
        ("WABA_ACCESS_TOKEN", re.compile(r"WABA_ACCESS_TOKEN\s*=\s*(?!changeme|example|placeholder|dummy|test)[A-Za-z0-9._-]{20,}", re.I)),
        ("DB_PASSWORD_URL", re.compile(r"postgres(?:ql)?(?:\+\w+)?://[^:\s]+:(?!uios_dev_password|password|changeme|example|placeholder|dev_password)[^@\s]{8,}@", re.I)),
    ]
    findings: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in EXCLUDED_SCAN_PARTS for part in path.parts):
            continue
        if path.name == ".env.example":
            continue
        try:
            if path.stat().st_size > 2_000_000:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for label, pattern in patterns:
            if pattern.search(text):
                findings.append(f"{label}: {path.relative_to(root)}")
    return findings


def get_route_paths() -> tuple[list[str], str | None]:
    code = """
import json
from app.main import app
print(json.dumps(sorted({route.path for route in app.routes})))
"""
    result = _run_python(code)
    if result.returncode != 0:
        return [], (result.stderr or result.stdout).strip()
    try:
        return json.loads(result.stdout), None
    except json.JSONDecodeError as exc:
        return [], f"route_json_decode_failed: {exc}"


def check_db() -> tuple[str, str]:
    code = """
from sqlalchemy import text
from app.db.session import engine
try:
    with engine.connect() as conn:
        conn.execute(text("select 1"))
except Exception as exc:
    print(f"DB_UNAVAILABLE: {exc.__class__.__name__}")
    raise SystemExit(2)
print("DB_VERIFIED")
"""
    result = _run_python(code)
    if result.returncode == 0:
        return "DB_VERIFIED", "database connection verified"
    detail = (result.stdout or result.stderr).strip().splitlines()
    note = detail[-1] if detail else "database connection not verified"
    return "DB_UNAVAILABLE", note


def _status(checks: dict[str, dict[str, str]], key: str, status: str, note: str) -> None:
    checks[key] = {"status": status, "note": note}


def collect_runtime_health(*, require_db: bool = False, require_docker: bool = False, strict: bool = False) -> dict[str, Any]:
    checks: dict[str, dict[str, str]] = {}

    if VENV_PYTHON.exists():
        _status(checks, "venv_python", "PASS", str(VENV_PYTHON))
    else:
        _status(checks, "venv_python", "FAIL", "VENV_PYTHON_MISSING")

    if VENV_PYTHON.exists():
        api_import = _run_python("from app.main import app; print(len(app.routes))")
        _status(checks, "api_import", "PASS" if api_import.returncode == 0 else "FAIL", "API import works" if api_import.returncode == 0 else "API import failed")
    else:
        _status(checks, "api_import", "FAIL", "VENV_PYTHON_MISSING")

    route_paths, route_error = get_route_paths() if VENV_PYTHON.exists() else ([], "VENV_PYTHON_MISSING")
    if route_error:
        _status(checks, "route_registry", "FAIL", route_error)
        _status(checks, "required_routes", "FAIL", "route registry unavailable")
        _status(checks, "forbidden_routes", "FAIL", "route registry unavailable")
    else:
        missing = sorted(REQUIRED_ROUTES - set(route_paths))
        forbidden = forbidden_route_findings(route_paths)
        _status(checks, "route_registry", "PASS", f"{len(route_paths)} routes registered")
        _status(checks, "required_routes", "PASS" if not missing else "FAIL", "all required routes registered" if not missing else f"missing routes: {missing}")
        _status(checks, "forbidden_routes", "PASS" if not forbidden else "FAIL", "no outbound-looking routes" if not forbidden else f"forbidden routes: {forbidden}")

    if VENV_PYTHON.exists():
        prop_import = _run_python("import property_core; print(property_core.__name__)")
        _status(checks, "property_core_import", "PASS" if prop_import.returncode == 0 else "FAIL", "property_core import works" if prop_import.returncode == 0 else "property_core import failed")
    else:
        _status(checks, "property_core_import", "FAIL", "VENV_PYTHON_MISSING")

    if VENV_PYTHON.exists():
        test_result = _run_unittest("apps.api.app.tests.test_health")
        _status(checks, "venv_test_runner", "PASS" if test_result.returncode == 0 else "FAIL", "unittest works through .venv" if test_result.returncode == 0 else "unittest failed through .venv")
    else:
        _status(checks, "venv_test_runner", "FAIL", "VENV_PYTHON_MISSING")

    package_json = ROOT / "apps" / "web" / "package.json"
    if package_json.exists():
        try:
            scripts = json.loads(package_json.read_text(encoding="utf-8")).get("scripts", {})
            missing_scripts = [script for script in ("typecheck", "build") if script not in scripts]
            _status(checks, "frontend_package", "PASS", "apps/web/package.json present")
            _status(checks, "frontend_scripts", "PASS" if not missing_scripts else "FAIL", "typecheck/build scripts present" if not missing_scripts else f"missing npm scripts: {missing_scripts}")
        except json.JSONDecodeError as exc:
            _status(checks, "frontend_package", "FAIL", f"package.json invalid: {exc}")
            _status(checks, "frontend_scripts", "FAIL", "package.json invalid")
    else:
        _status(checks, "frontend_package", "FAIL", "apps/web/package.json missing")
        _status(checks, "frontend_scripts", "FAIL", "apps/web/package.json missing")

    migration_files = sorted((ROOT / "apps" / "api" / "app" / "db" / "migrations" / "versions").glob("*.py"))
    migration_files = [path for path in migration_files if path.name != "__init__.py"]
    _status(checks, "migration_files", "PASS" if migration_files else "FAIL", f"{len(migration_files)} migration files" if migration_files else "migration files missing")

    if VENV_PYTHON.exists():
        db_status, db_note = check_db()
        _status(checks, "database", "FAIL" if require_db and db_status != "DB_VERIFIED" else db_status, db_note)
        seed_status = "SEED_NOT_RUN_BY_HEALTH_CHECK" if db_status == "DB_VERIFIED" else "SEED_BLOCKED_DB_UNAVAILABLE"
        _status(checks, "seed", "WARN" if seed_status.startswith("SEED_") else "PASS", seed_status)
    else:
        _status(checks, "database", "FAIL" if require_db else "DB_UNAVAILABLE", "VENV_PYTHON_MISSING")
        _status(checks, "seed", "WARN", "SEED_BLOCKED_DB_UNAVAILABLE")

    docker_path = shutil.which("docker")
    if docker_path:
        _status(checks, "docker", "DOCKER_AVAILABLE", docker_path)
    else:
        _status(checks, "docker", "FAIL" if require_docker else "DOCKER_MISSING", "Docker command not found")

    old_uios_findings = scan_old_uios_dependencies(ROOT)
    _status(checks, "old_uios_dependency_scan", "PASS" if not old_uios_findings else "FAIL", "no old UIOS runtime dependency in apps/packages" if not old_uios_findings else f"findings: {old_uios_findings[:5]}")

    secret_findings = scan_obvious_secrets(ROOT)
    _status(checks, "secret_scan", "PASS" if not secret_findings else "FAIL", "no obvious real secrets" if not secret_findings else f"findings: {secret_findings[:5]}")

    fail_count = sum(1 for item in checks.values() if item["status"] == "FAIL")
    warning_statuses = {"WARN", "DB_UNAVAILABLE", "DOCKER_MISSING", "SEED_BLOCKED_DB_UNAVAILABLE", "SEED_NOT_RUN_BY_HEALTH_CHECK"}
    warn_count = sum(1 for item in checks.values() if item["status"] in warning_statuses)
    verdict = "FAIL" if fail_count else ("PASS_WITH_ENV_WARNINGS" if warn_count else "PASS")
    if strict and fail_count:
        verdict = "FAIL"

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "script": "saas_runtime_health_check",
        "strict": strict,
        "require_db": require_db,
        "require_docker": require_docker,
        "checks": checks,
        "summary": {"fail_count": fail_count, "warn_count": warn_count},
        "verdict": verdict,
    }


def print_human(payload: dict[str, Any]) -> None:
    print("UIOS Property Command Center SaaS runtime health check")
    for key, item in payload["checks"].items():
        print(f"{item['status']}: {key} - {item['note']}")
    print(f"verdict={payload['verdict']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SaaS-native runtime health check")
    parser.add_argument("--json", action="store_true", help="print JSON output")
    parser.add_argument("--strict", action="store_true", help="fail on any required code/docs/safety check failure")
    parser.add_argument("--require-db", action="store_true", help="fail if the configured DB is unavailable")
    parser.add_argument("--require-docker", action="store_true", help="fail if Docker is unavailable")
    parser.add_argument("--output", default=None, help="write JSON report to this path")
    args = parser.parse_args(argv)

    payload = collect_runtime_health(require_db=args.require_db, require_docker=args.require_docker, strict=args.strict)
    if args.output:
        output = Path(args.output)
        if not output.is_absolute():
            output = ROOT / output
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    elif not args.json:
        default_output = RESULTS_DIR / "saas_runtime_health_latest.json"
        default_output.parent.mkdir(parents=True, exist_ok=True)
        default_output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print_human(payload)

    return 1 if payload["verdict"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
