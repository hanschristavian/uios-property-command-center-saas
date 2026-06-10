from __future__ import annotations

import unittest

from property_core.buyer_request_parser import parse_buyer_request_text
from property_core.listing_parser import parse_listing_text


class ParserTest(unittest.TestCase):
    def test_listing_parser(self) -> None:
        result = parse_listing_text("Rumah Mulyosari 1.5M LT 120 LB 90 KT 3 KM 2")
        self.assertIn("Rumah Mulyosari", result.title or "")
        self.assertEqual(result.area, "Mulyosari")
        self.assertEqual(result.price, 1_500_000_000)
        self.assertEqual(result.property_type, "house")
        self.assertEqual(result.land_size, 120)

    def test_multi_listing_fail_closed(self) -> None:
        result = parse_listing_text("1. Rumah Mulyosari 1.5M\n2. Rumah Wiyung 2M")
        self.assertIn("ambiguous_multi_listing_blob", result.warnings)
        self.assertEqual(result.confidence, "low")

    def test_buyer_request_parser(self) -> None:
        result = parse_buyer_request_text("Cari rumah Wiyung 800jt-1.5M KPR urgent")
        self.assertEqual(result.preferred_area, "Wiyung")
        self.assertEqual(result.budget_min, 800_000_000)
        self.assertEqual(result.financing, "kpr")
        self.assertEqual(result.timeline, "urgent")
        self.assertEqual(result.request_type, "buyer")

    def test_buyer_request_rent_and_intent(self) -> None:
        result = parse_buyer_request_text("Sewa rumah Manyar 80-120jt tahunan untuk tinggal")
        self.assertEqual(result.preferred_area, "Manyar")
        self.assertEqual(result.request_type, "renter")
        self.assertEqual(result.intent_hint, "own_use")


if __name__ == "__main__":
    unittest.main()
