from __future__ import annotations

import unittest

from property_core.area_normalizer import normalize_area
from property_core.area_normalizer import macro_area


class AreaNormalizerTest(unittest.TestCase):
    def test_alias(self) -> None:
        result = normalize_area("sby timur")
        self.assertEqual(result.canonical_area, "Surabaya Timur")
        self.assertEqual(result.confidence, "high")

    def test_unknown_warns(self) -> None:
        result = normalize_area("Area Tidak Ada")
        self.assertIsNone(result.canonical_area)
        self.assertIn("unknown_area", result.warnings)

    def test_macro_area(self) -> None:
        self.assertEqual(macro_area("Mulyosari"), "Surabaya Timur")


if __name__ == "__main__":
    unittest.main()
