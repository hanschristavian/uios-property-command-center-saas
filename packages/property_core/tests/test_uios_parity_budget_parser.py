from __future__ import annotations

import json
import unittest
from pathlib import Path

from property_core.budget_parser import parse_budget, parse_property_budget_range


FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "uios_parity"


class UIOSParityBudgetParserTest(unittest.TestCase):
    def test_budget_cases_match_uios_reference_behavior(self) -> None:
        cases = json.loads((FIXTURES / "budget_cases.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(raw=case["raw"]):
                result = parse_budget(case["raw"], rent_context=bool(case.get("rent_context")))
                self.assertEqual(result.min_value, case["min"])
                self.assertEqual(result.max_value, case["max"])
                if case.get("warning"):
                    self.assertIn(case["warning"], result.warnings)

    def test_require_unit_blocks_unitless_request_budget(self) -> None:
        self.assertIsNone(parse_property_budget_range("150-200", require_unit=True))


if __name__ == "__main__":
    unittest.main()
