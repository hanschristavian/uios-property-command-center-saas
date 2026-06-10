from __future__ import annotations

import json
import unittest
from pathlib import Path

from property_core.listing_parser import parse_listing_text


FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "uios_parity"


class UIOSParityListingParserTest(unittest.TestCase):
    def test_listing_parser_cases(self) -> None:
        cases = json.loads((FIXTURES / "listing_text_cases.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(name=case["name"]):
                result = parse_listing_text(case["raw"])
                if case.get("warning"):
                    self.assertIn(case["warning"], result.warnings)
                    continue
                self.assertEqual(result.area, case["area"])
                self.assertEqual(result.price, case["price"])
                if "property_type" in case:
                    self.assertEqual(result.property_type, case["property_type"])
                if "land_size" in case:
                    self.assertEqual(result.land_size, case["land_size"])
                if "building_size" in case:
                    self.assertEqual(result.building_size, case["building_size"])
                if "bedrooms" in case:
                    self.assertEqual(result.bedrooms, case["bedrooms"])
                if "bathrooms" in case:
                    self.assertEqual(result.bathrooms, case["bathrooms"])
                if "agent_phone" in case:
                    self.assertEqual(result.agent_phone, case["agent_phone"])


if __name__ == "__main__":
    unittest.main()
