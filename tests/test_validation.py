"""Identifier checks required before indexing records."""
import json
import unittest
from pathlib import Path
from forestqa.validation import validate_stands

FIXTURES = Path(__file__).with_name("fixtures")

class ValidationTests(unittest.TestCase):
    def test_synthetic_valid_stands_are_accepted(self):
        rows = json.loads((FIXTURES / "valid_stands.json").read_text(encoding="utf-8"))
        validate_stands(rows)

    def test_duplicate_and_missing_identifiers_are_rejected(self):
        cases = json.loads((FIXTURES / "invalid_stands.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(case=case["name"]), self.assertRaisesRegex(ValueError, case["error"]):
                validate_stands(case["rows"])

    def test_empty_dataset_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            validate_stands([])
