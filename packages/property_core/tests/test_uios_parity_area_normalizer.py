from __future__ import annotations

import json
import unittest
from pathlib import Path

from property_core.area_normalizer import macro_area, normalize_area


FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "uios_parity"


class UIOSParityAreaNormalizerTest(unittest.TestCase):
    def test_area_aliases_and_macros_match_reference_subset(self) -> None:
        cases = json.loads((FIXTURES / "area_cases.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(raw=case["raw"]):
                result = normalize_area(case["raw"])
                self.assertEqual(result.canonical_area, case["canonical"])
                self.assertEqual(result.macro_area, case["macro"])
                self.assertEqual(macro_area(result.canonical_area), case["macro"])


if __name__ == "__main__":
    unittest.main()
