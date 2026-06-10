from __future__ import annotations

import json
import unittest
from pathlib import Path

from property_core.match_engine import score_listing


FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "uios_parity"


class UIOSParityMatchEngineTest(unittest.TestCase):
    def test_match_explanations_and_blockers(self) -> None:
        cases = json.loads((FIXTURES / "match_cases.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(request=case["request"]["id"]):
                result = score_listing(case["request"], case["listing"])
                if case.get("min_score"):
                    self.assertGreaterEqual(result.score, case["min_score"])
                for explanation in case.get("explanations", []):
                    self.assertIn(explanation, result.explanations)
                for blocked in case.get("blocked", []):
                    self.assertIn(blocked, result.blocked_reasons)


if __name__ == "__main__":
    unittest.main()
