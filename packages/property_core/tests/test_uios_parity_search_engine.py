from __future__ import annotations

import json
import unittest
from pathlib import Path

from property_core.search_engine import search_buyer_requests, search_listings, search_sold_comps


FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "uios_parity"


class UIOSParitySearchEngineTest(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = json.loads((FIXTURES / "search_cases.json").read_text(encoding="utf-8"))

    def test_area_budget_sold_and_full_context_search(self) -> None:
        result = search_listings(self.fixture["listings"], "Mulyosari 1-1.5M", sold_comps=self.fixture["sold_comps"])
        ids = [row["listing_id"] for row in result["results"]]
        self.assertIn("LIST-MULYO", ids)
        self.assertNotIn("LIST-SOLD", ids)
        self.assertEqual(result["summary"]["sold_hidden"], 1)

        full = search_listings(self.fixture["listings"], "Mulyosari 1-1.5M", sold_comps=self.fixture["sold_comps"], full_context=True)
        self.assertIn("raw_context", full["results"][0])

        include_sold = search_listings(self.fixture["listings"], "Mulyosari 1-1.5M --include-sold", sold_comps=self.fixture["sold_comps"])
        self.assertIn("LIST-SOLD", [row["listing_id"] for row in include_sold["results"]])

    def test_macro_and_fallback_search(self) -> None:
        macro = search_listings(self.fixture["listings"], "Surabaya Timur 1-1.5M", sold_comps=[])
        self.assertIn("LIST-MANYAR", [row["listing_id"] for row in macro["results"]])

        fallback = search_listings(self.fixture["listings"], "Babatan Pratama 1-2M", sold_comps=[])
        self.assertTrue(fallback["summary"]["fallback_used"])
        self.assertIn("LIST-WIYUNG", [row["listing_id"] for row in fallback["results"]])
        self.assertNotIn("LIST-WIYUNG-OVER", [row["listing_id"] for row in fallback["results"]])

    def test_duplicate_collapse_and_request_search(self) -> None:
        result = search_listings(self.fixture["listings"], "Manyar 1-1.5M", sold_comps=[])
        ids = [row["listing_id"] for row in result["results"]]
        self.assertIn("LIST-DUP-B", ids)
        self.assertNotIn("LIST-DUP-A", ids)
        self.assertGreaterEqual(result["summary"]["duplicate_collapsed"], 1)

        requests = search_buyer_requests(self.fixture["buyer_requests"], "Surabaya Barat 1.5-2M")
        self.assertEqual([row["id"] for row in requests["results"]], ["REQ-WEST"])

    def test_sold_comp_search_uses_sold_only_rows(self) -> None:
        result = search_sold_comps(self.fixture["sold_comps"], "Mulyosari 1-1.5M")
        self.assertEqual(result["summary"]["source"], "sold_comps_only")
        self.assertEqual(result["results"][0]["sold_id"], "SOLD-COMP-1")


if __name__ == "__main__":
    unittest.main()
