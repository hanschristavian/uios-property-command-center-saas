from __future__ import annotations

import unittest

from property_core.waba_lead_summary import build_waba_lead_summary


class WabaLeadSummaryParityTest(unittest.TestCase):
    def test_extracts_clear_area_budget_without_ambiguous_budget_question(self) -> None:
        summary = build_waba_lead_summary([{"direction": "INBOUND", "body": "Ada rumah Mulyosari budget 1.5M?"}])

        self.assertEqual(summary["area_label"], "Mulyosari")
        self.assertEqual(summary["budget_min"], 1_500_000_000)
        self.assertEqual(summary["budget_max"], 1_500_000_000)
        self.assertFalse(summary["budget_uncertain"])
        self.assertNotIn("maksudnya sekitar 1,5 miliar", summary["suggested_reply"])
        self.assertFalse(summary["outbound_sent"])
        self.assertFalse(summary["llm_called"])

    def test_detects_financing_use_case_timeline_and_missing_questions(self) -> None:
        summary = build_waba_lead_summary([{"direction": "INBOUND", "body": "Cari rumah Pakuwon budget 1.7-1.9M KPR 3 bulan untuk investasi"}])

        self.assertEqual(summary["area_label"], "Pakuwon")
        self.assertEqual(summary["budget_min"], 1_700_000_000)
        self.assertEqual(summary["budget_max"], 1_900_000_000)
        self.assertEqual(summary["financing_label"], "KPR")
        self.assertEqual(summary["timeline"], "3_months")
        self.assertEqual(summary["use_case"], "investment")
        self.assertNotIn("financing", summary["missing_fields"])
        self.assertIn("Siap", summary["suggested_reply"])

    def test_ambiguous_budget_requires_human_clarification(self) -> None:
        summary = build_waba_lead_summary([{"direction": "INBOUND", "body": "Budget sekitar 1.5 area Manyar"}])

        self.assertEqual(summary["area_label"], "Manyar")
        self.assertTrue(summary["budget_uncertain"])
        self.assertIn("maksudnya sekitar 1,5 miliar", summary["suggested_reply"])


if __name__ == "__main__":
    unittest.main()
