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
SCRIPT = ROOT / "scripts" / "paid_pilot_gate_check.py"
WRAPPER = ROOT / "scripts" / "paid_pilot_gate_check.sh"
VENV_PYTHON = ROOT / ".venv" / "bin" / "python"


def load_gate_module():
    spec = importlib.util.spec_from_file_location("paid_pilot_gate_check", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("could_not_load_paid_pilot_gate_check")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


class PaidPilotGateCheckTest(unittest.TestCase):
    def test_scripts_exist(self) -> None:
        self.assertTrue(SCRIPT.is_file())
        self.assertTrue(WRAPPER.is_file())

    def test_default_mode_exits_zero_but_keeps_gate_blocked(self) -> None:
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "gate.json"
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
            self.assertEqual(payload["verdict"], "PAID_PILOT_GATE_BLOCKED")
            self.assertFalse(payload["paid_branch_pilot_ready"])

    def test_require_ready_fails_closed_while_evidence_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "gate-fail.json"
            result = subprocess.run(
                [str(VENV_PYTHON), str(SCRIPT), "--require-ready", "--json", "--output", str(output)],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertIn(payload["verdict"], {"PAID_PILOT_GATE_FAIL", "PAID_PILOT_GATE_BLOCKED"})
            self.assertFalse(payload["paid_branch_pilot_ready"])

    def test_evidence_tracker_parses_required_rows(self) -> None:
        module = load_gate_module()
        evidence = module._parse_evidence_tracker()
        self.assertIn("DPA/data policy approval", evidence)
        self.assertIn("Billing/payment operating plan", evidence)
        self.assertIn("External security review", evidence)


if __name__ == "__main__":
    unittest.main()
