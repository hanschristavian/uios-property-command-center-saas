from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
SCRIPT = ROOT / "scripts" / "staging_deployment_drill.py"
WRAPPER = ROOT / "scripts" / "staging_deployment_drill.sh"
VENV_PYTHON = ROOT / ".venv" / "bin" / "python"


def load_staging_drill_module():
    spec = importlib.util.spec_from_file_location("staging_deployment_drill", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("could_not_load_staging_deployment_drill")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


class StagingDeploymentDrillTest(unittest.TestCase):
    def test_scripts_exist(self) -> None:
        self.assertTrue(SCRIPT.is_file())
        self.assertTrue(WRAPPER.is_file())

    def test_default_mode_exits_zero_but_stays_blocked_without_target(self) -> None:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "staging.json"
            result = subprocess.run(
                [str(VENV_PYTHON), str(SCRIPT), "--json", "--output", str(output)],
                cwd=ROOT,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["verdict"], "STAGING_DRILL_BLOCKED_EXTERNAL_TARGET")
            self.assertFalse(payload["paid_branch_pilot_ready"])
            self.assertEqual(payload["readiness_cap"], "FRIENDLY_PILOT_READY")

    def test_require_target_fails_closed_without_urls(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "staging-fail.json"
            result = subprocess.run(
                [str(VENV_PYTHON), str(SCRIPT), "--require-target", "--json", "--output", str(output)],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["verdict"], "STAGING_DRILL_FAIL")
            self.assertIn("staging API URL required but missing", payload["blockers"])

    def test_secret_scan_ignores_staging_example_placeholders(self) -> None:
        module = load_staging_drill_module()
        findings = module._secret_findings(ROOT)
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
