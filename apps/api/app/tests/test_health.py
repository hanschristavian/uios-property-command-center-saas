from __future__ import annotations

import unittest


class HealthImportTest(unittest.TestCase):
    def test_api_module_imports(self) -> None:
        from app.main import app

        self.assertTrue(hasattr(app, "routes"))


if __name__ == "__main__":
    unittest.main()
