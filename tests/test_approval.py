"""REQ-02: discrepancies and empty comparisons cannot be approved."""
import unittest
from forestqa.approval import can_approve

class ApprovalTests(unittest.TestCase):
    def test_discrepancy_blocks_approval(self):
        self.assertFalse(can_approve([{"status": "FAIL"}]))

    def test_empty_comparison_blocks_approval(self):
        self.assertFalse(can_approve([]))

    def test_all_pass_allows_approval(self):
        self.assertTrue(can_approve([{"status": "PASS"}, {"status": "PASS"}]))
