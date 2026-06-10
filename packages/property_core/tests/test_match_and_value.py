from __future__ import annotations

import unittest

from property_core.match_engine import match_buyer_request_to_listings, score_listing
from property_core.sold_comp_value import value_check


class MatchAndValueTest(unittest.TestCase):
    def test_match_scores_explainable(self) -> None:
        request = {
            "id": "req-1",
            "budget_min": 800_000_000,
            "budget_max": 1_500_000_000,
            "preferred_area": "Mulyosari",
            "property_type": "house",
            "min_bedrooms": 3,
        }
        listing = {
            "id": "listing-1",
            "price": 1_300_000_000,
            "area": "Mulyosari",
            "property_type": "house",
            "bedrooms": 3,
        }
        result = score_listing(request, listing)
        self.assertGreaterEqual(result.score, 90)
        self.assertEqual(result.confidence, "high")
        self.assertIn("budget_overlap", result.explanations)

    def test_match_filters_low_score(self) -> None:
        request = {"id": "req-1", "budget_min": 800_000_000, "budget_max": 900_000_000, "preferred_area": "Wiyung"}
        listings = [{"id": "listing-1", "price": 1_300_000_000, "area": "Mulyosari"}]
        self.assertEqual(match_buyer_request_to_listings(request, listings), [])

    def test_value_check_under_market(self) -> None:
        listing = {"area": "Mulyosari", "price": 1_000_000_000, "land_size": 100, "building_size": 120}
        comps = [
            {"area": "Mulyosari", "sold_price": 1_300_000_000, "land_size": 100, "building_size": 120},
            {"area": "Mulyosari", "sold_price": 1_250_000_000, "land_size": 95, "building_size": 118},
            {"area": "Mulyosari", "sold_price": 1_350_000_000, "land_size": 105, "building_size": 124},
        ]
        result = value_check(listing, comps)
        self.assertEqual(result.verdict, "UNDER_MARKET_STRONG")
        self.assertEqual(result.comps_used, 3)
        self.assertIn("decision_support_not_valuation", result.warnings)

    def test_value_check_insufficient(self) -> None:
        listing = {"area": "Mulyosari", "price": 1_000_000_000}
        result = value_check(listing, [{"area": "Mulyosari", "sold_price": 1_200_000_000}])
        self.assertEqual(result.verdict, "INSUFFICIENT_SOLD_COMPS")


if __name__ == "__main__":
    unittest.main()
