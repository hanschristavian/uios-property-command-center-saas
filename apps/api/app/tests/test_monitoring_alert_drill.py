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
SCRIPT = ROOT / "scripts" / "monitoring_alert_drill.py"
WRAPPER = ROOT / "scripts" / "monitoring_alert_drill.sh"
VENV_PYTHON = ROOT / ".venv" / "bin" / "python"


def load_monitoring_module():
    spec = importlib.util.spec_from_file_location("monitoring_alert_drill", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("could_not_load_monitoring_alert_drill")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


class MonitoringAlertDrillTest(unittest.TestCase):
    def test_scripts_exist(self) -> None:
        self.assertTrue(SCRIPT.is_file())
        self.assertTrue(WRAPPER.is_file())

    def test_default_mode_exits_zero_with_external_alert_blocked(self) -> None:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "monitoring.json"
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
            self.assertEqual(payload["verdict"], "MONITORING_ALERT_DRILL_LOCAL_PASS_EXTERNAL_ALERT_BLOCKED")
            self.assertFalse(payload["paid_branch_pilot_ready"])
            self.assertFalse(payload["synthetic_alert"]["safety_boundaries"]["waba_send_enabled"])

    def test_require_external_fails_closed_without_urls_and_alert_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "monitoring-fail.json"
            result = subprocess.run(
                [str(VENV_PYTHON), str(SCRIPT), "--require-external", "--json", "--output", str(output)],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["verdict"], "MONITORING_ALERT_DRILL_FAIL")
            self.assertIn("external monitoring alert evidence required but missing", payload["blockers"])

    def test_synthetic_alert_payload_is_safe(self) -> None:
        module = load_monitoring_module()
        payload = module._synthetic_alert_payload()
        self.assertFalse(payload["safety_boundaries"]["waba_send_enabled"])
        self.assertFalse(payload["safety_boundaries"]["meta_api_enabled"])
        self.assertFalse(payload["safety_boundaries"]["live_llm_enabled"])
        self.assertFalse(payload["safety_boundaries"]["whatsapp_scraping_enabled"])


if __name__ == "__main__":
    unittest.main()
