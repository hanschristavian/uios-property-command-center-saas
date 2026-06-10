from __future__ import annotations

import json
import unittest
from pathlib import Path

from property_core.buyer_request_parser import parse_buyer_request_text


FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "uios_parity"


class UIOSParityBuyerRequestParserTest(unittest.TestCase):
    def test_buyer_request_cases(self) -> None:
        cases = json.loads((FIXTURES / "buyer_request_text_cases.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(raw=case["raw"]):
                result = parse_buyer_request_text(case["raw"])
                self.assertEqual(result.preferred_area, case["area"])
                self.assertEqual(result.budget_min, case.get("budget_min"))
                self.assertEqual(result.budget_max, case.get("budget_max"))
                self.assertEqual(result.request_type, case.get("request_type", result.request_type))
                if case.get("financing"):
                    self.assertEqual(result.financing, case["financing"])
                if case.get("timeline"):
                    self.assertEqual(result.timeline, case["timeline"])


if __name__ == "__main__":
    unittest.main()
