from __future__ import annotations

import unittest

from property_core.budget_parser import parse_budget


class BudgetParserTest(unittest.TestCase):
    def test_miliar_shorthand(self) -> None:
        result = parse_budget("1.5M")
        self.assertEqual(result.min_value, 1_500_000_000)
        self.assertEqual(result.max_value, 1_500_000_000)
        self.assertEqual(result.confidence, "high")

    def test_comma_decimal(self) -> None:
        result = parse_budget("budget 1,5M")
        self.assertEqual(result.max_value, 1_500_000_000)

    def test_juta_to_miliar_range(self) -> None:
        result = parse_budget("800jt-1.5M")
        self.assertEqual(result.min_value, 800_000_000)
        self.assertEqual(result.max_value, 1_500_000_000)

    def test_plain_left_range_inherits_juta_when_right_is_miliar(self) -> None:
        result = parse_budget("800-1.5M")
        self.assertEqual(result.min_value, 800_000_000)
        self.assertEqual(result.max_value, 1_500_000_000)
        self.assertIn("left_range_number_interpreted_as_juta", result.warnings)

    def test_max_budget(self) -> None:
        result = parse_budget("max 2M nego")
        self.assertIsNone(result.min_value)
        self.assertEqual(result.max_value, 2_000_000_000)
        self.assertIn("ceiling_budget", result.warnings)

    def test_rent_context_range(self) -> None:
        result = parse_budget("80-120jt", rent_context=True)
        self.assertEqual(result.min_value, 80_000_000)
        self.assertEqual(result.max_value, 120_000_000)

    def test_yearly_rent_warning(self) -> None:
        result = parse_budget("sewa tahunan 80-120jt", rent_context=True)
        self.assertIn("rent_or_yearly_context_check_required", result.warnings)


if __name__ == "__main__":
    unittest.main()
