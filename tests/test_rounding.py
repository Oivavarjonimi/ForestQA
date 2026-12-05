"""Decimal arithmetic checks; business rounding policy remains unapproved."""
import unittest
from decimal import Decimal
from forestqa.business_rules import harvestable_volume

class DecimalArithmeticTests(unittest.TestCase):
    def test_decimal_arithmetic_does_not_introduce_binary_float_error(self):
        # REQ-01 arithmetic: (0.3 - 0.1) * 3 = 0.6, with no rounding policy assumed.
        self.assertEqual(harvestable_volume("0.3", "0.1", "3"), Decimal("0.6"))

    def test_fully_protected_area_produces_zero(self):
        self.assertEqual(harvestable_volume("5", "5", "80"), Decimal("0"))
