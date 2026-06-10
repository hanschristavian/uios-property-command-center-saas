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
SCRIPT = ROOT / "scripts" / "mfa_recovery_drill.py"
WRAPPER = ROOT / "scripts" / "mfa_recovery_drill.sh"
VENV_PYTHON = ROOT / ".venv" / "bin" / "python"


def load_mfa_drill_module():
    spec = importlib.util.spec_from_file_location("mfa_recovery_drill", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("could_not_load_mfa_recovery_drill")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


class MfaRecoveryDrillTest(unittest.TestCase):
    def test_scripts_exist(self) -> None:
        self.assertTrue(SCRIPT.is_file())
        self.assertTrue(WRAPPER.is_file())

    def test_default_mode_exits_zero_with_policy_blocked(self) -> None:
        env = os.environ.copy()
        env.pop("MFA_ROLLOUT_APPROVED", None)
        env.pop("MFA_RECOVERY_OWNER", None)
        env.pop("SSO_DECISION", None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "mfa-drill.json"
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
            self.assertEqual(payload["verdict"], "MFA_RECOVERY_DRILL_LOCAL_PASS_POLICY_BLOCKED")
            self.assertFalse(payload["paid_branch_pilot_ready"])
            self.assertTrue(payload["no_send_status"])
            self.assertTrue(payload["old_uios_dependency_status"])

    def test_require_policy_fails_closed_without_policy_evidence(self) -> None:
        env = os.environ.copy()
        env.pop("MFA_ROLLOUT_APPROVED", None)
        env.pop("MFA_RECOVERY_OWNER", None)
        env.pop("SSO_DECISION", None)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "mfa-drill-fail.json"
            result = subprocess.run(
                [str(VENV_PYTHON), str(SCRIPT), "--require-policy", "--json", "--output", str(output)],
                cwd=ROOT,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["verdict"], "MFA_RECOVERY_DRILL_FAIL")
            self.assertIn("MFA rollout policy evidence required but missing", payload["blockers"])

    def test_module_declares_required_routes_and_model_markers(self) -> None:
        module = load_mfa_drill_module()
        self.assertIn("/auth/mfa/verify-login", module.REQUIRED_ROUTES)
        self.assertIn("mfa_totp_secret", module.REQUIRED_MODEL_MARKERS)
        self.assertIn("AuthMfaRecoveryCode", module.REQUIRED_MODEL_MARKERS)


if __name__ == "__main__":
    unittest.main()
