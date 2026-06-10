from __future__ import annotations

import json
import unittest
from pathlib import Path

from property_core.sold_comp_value import value_check


FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "uios_parity"


class UIOSParitySoldCompValueTest(unittest.TestCase):
    def test_value_check_verdicts_and_disclaimer(self) -> None:
        fixture = json.loads((FIXTURES / "sold_comp_value_cases.json").read_text(encoding="utf-8"))
        for case in fixture["cases"]:
            with self.subTest(price=case["price"]):
                listing = dict(fixture["base_listing"], price=case["price"])
                comps = case.get("comps") or fixture["comps"]
                result = value_check(listing, comps)
                self.assertEqual(result.verdict, case["verdict"])
                self.assertIn("not a guaranteed valuation", result.disclaimer)
                self.assertIn("decision_support_not_valuation", result.warnings)


if __name__ == "__main__":
    unittest.main()
