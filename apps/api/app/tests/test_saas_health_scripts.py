from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
RUNTIME_SCRIPT = ROOT / "scripts" / "saas_runtime_health_check.py"
BOOT_SCRIPT = ROOT / "scripts" / "saas_boot_check.py"
VENV_PYTHON = ROOT / ".venv" / "bin" / "python"


def load_runtime_module():
    spec = importlib.util.spec_from_file_location("saas_runtime_health_check", RUNTIME_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("could_not_load_runtime_health_script")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


class SaasHealthScriptsTest(unittest.TestCase):
    def test_scripts_exist(self) -> None:
        self.assertTrue(BOOT_SCRIPT.is_file())
        self.assertTrue(RUNTIME_SCRIPT.is_file())

    def test_forbidden_route_scan_catches_fake_send_route(self) -> None:
        module = load_runtime_module()
        findings = module.forbidden_route_findings(["/health", "/waba/send", "/messages/send"])
        self.assertEqual(findings, ["/messages/send", "/waba/send"])

    def test_old_uios_dependency_scan_passes_for_runtime_code(self) -> None:
        module = load_runtime_module()
        self.assertEqual(module.scan_old_uios_dependencies(ROOT), [])

    def test_runtime_default_exits_zero_when_docker_missing_but_imports_pass(self) -> None:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PATH"] = str(VENV_PYTHON.parent)
        result = subprocess.run(
            [str(VENV_PYTHON), str(RUNTIME_SCRIPT), "--json"],
            cwd=ROOT,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        payload = json.loads(result.stdout)
        self.assertIn(payload["verdict"], {"PASS", "PASS_WITH_ENV_WARNINGS"})
        self.assertEqual(payload["checks"]["docker"]["status"], "DOCKER_MISSING")
        self.assertEqual(payload["checks"]["api_import"]["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
