"""REQ-01 independent business examples and safe identifier matching."""
import json
import unittest
from pathlib import Path
from forestqa.business_rules import harvestable_volume
from forestqa.comparison import compare_records

class ComparisonTests(unittest.TestCase):
    def test_documented_business_cases(self):
        cases = json.loads((Path(__file__).with_name("fixtures") / "business_cases.json")
                           .read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(case=case["id"]):
                self.assertEqual(str(harvestable_volume(case["area"], case["protected"],
                                                       case["density"])), case["expected"])

    def test_duplicate_identifiers_are_not_silently_overwritten(self):
        rows = [{"id": "F-001", "name": "Synthetic", "harvestable": 1000}] * 2
        with self.assertRaisesRegex(ValueError, "Duplicate ID"):
            compare_records(rows, rows)

    def test_mismatched_identifiers_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "identifiers"):
            compare_records([{"id": "F-001", "name": "Synthetic", "harvestable": 1000}],
                            [{"id": "F-002", "name": "Synthetic", "harvestable": 960}])
