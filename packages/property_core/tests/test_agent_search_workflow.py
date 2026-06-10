from __future__ import annotations

import unittest

from property_core.search_engine import search_buyer_requests, search_listings, search_sold_comps


class AgentSearchWorkflowTest(unittest.TestCase):
    def test_listing_search_macro_fallback_duplicate_sold_and_bounded_full_context(self) -> None:
        listings = [
            {"listing_id": "A", "title": "Rumah Mulyosari", "area": "Mulyosari", "price": 1_450_000_000, "property_type": "house", "status": "ACTIVE", "source_message_key": "same", "updated_at": "2026-05-01", "raw_post_text": "Rumah Mulyosari harga 1.45M LT 120"},
            {"listing_id": "B", "title": "Rumah Mulyosari repost", "area": "Mulyosari", "price": 1_430_000_000, "property_type": "house", "status": "ACTIVE", "source_message_key": "same", "updated_at": "2026-05-02", "raw_post_text": "Rumah Mulyosari harga 1.43M LT 120"},
            {"listing_id": "C", "title": "Rumah Mulyosari lain", "area": "Mulyosari", "price": 1_490_000_000, "property_type": "house", "status": "ACTIVE", "source_message_key": "other", "updated_at": "2026-05-02"},
            {"listing_id": "SOLD", "title": "Rumah Mulyosari sold", "area": "Mulyosari", "price": 1_300_000_000, "property_type": "house", "status": "SOLD"},
            {"listing_id": "FALLBACK", "title": "Rumah Wiyung", "area": "Wiyung", "price": 1_300_000_000, "property_type": "house", "status": "ACTIVE"},
        ]
        sold_comps = [{"sold_id": "SC", "source_listing_id": "SOLD", "area": "Mulyosari", "sold_price": 1_250_000_000}]

        result = search_listings(listings, "Mulyosari 1-1.5M", sold_comps=sold_comps, full_context=True, limit=1)
        self.assertEqual([row["listing_id"] for row in result["results"]], ["B"])
        self.assertEqual(result["summary"]["duplicate_collapsed"], 1)
        self.assertEqual(result["summary"]["sold_hidden"], 1)
        self.assertTrue(result["summary"]["bounded"])
        self.assertIn("raw_context", result["results"][0])

        fallback = search_listings(listings, "Babatan Pratama 1-1.5M", sold_comps=[])
        self.assertTrue(fallback["summary"]["fallback_used"])
        self.assertEqual(fallback["results"][0]["listing_id"], "FALLBACK")

    def test_buyer_renter_filtering_and_sold_comp_source_separation(self) -> None:
        requests = [
            {"id": "BUY", "preferred_area": "Pakuwon", "budget_min": 1_500_000_000, "budget_max": 2_000_000_000, "request_type": "buyer"},
            {"id": "RENT", "preferred_area": "Pakuwon", "budget_min": 80_000_000, "budget_max": 120_000_000, "request_type": "renter"},
            {"id": "UNKNOWN", "preferred_area": "Pakuwon", "budget_min": 1_600_000_000, "budget_max": 1_700_000_000, "request_type": "unknown"},
        ]

        buyer = search_buyer_requests(requests, "Pakuwon 1.5-2M")
        self.assertEqual([row["id"] for row in buyer["results"]], ["BUY"])
        buyer_with_unknown = search_buyer_requests(requests, "Pakuwon 1.5-2M", include_unknown=True)
        self.assertEqual([row["id"] for row in buyer_with_unknown["results"]], ["BUY", "UNKNOWN"])
        renter = search_buyer_requests(requests, "Pakuwon 80-120jt", request_type="renter")
        self.assertEqual([row["id"] for row in renter["results"]], ["RENT"])

        comps = search_sold_comps([{"sold_id": "SC", "area": "Pakuwon", "sold_price": 1_800_000_000, "source_message_key": "msg-1"}], "Pakuwon 1.5-2M")
        self.assertEqual(comps["summary"]["source"], "sold_comps_only")
        self.assertEqual(comps["results"][0]["source_message_key"], "msg-1")


if __name__ == "__main__":
    unittest.main()
