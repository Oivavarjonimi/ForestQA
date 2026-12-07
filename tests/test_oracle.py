"""Independent reference checks: user-approved REQ-01 examples and fail-closed coverage."""
from decimal import Decimal
import unittest
from forestqa.oracle import verify_results

SOURCE = [('F-001', 'Synthetic', 12, 2, 100)]
CASES = [{'id': 'F-001', 'area': '12', 'protected': '2', 'density': '100', 'expected': '1000'}]

def comparison(legacy=1000, modern=1000):
    return [{'id': 'F-001', 'legacy': legacy, 'modern': modern, 'delta': modern - legacy,
             'status': 'PASS' if legacy == modern else 'FAIL'}]

class OracleTests(unittest.TestCase):
    def test_both_erp_outputs_must_match_the_independent_value(self):
        for old, new, expected in ((1000, 1000, 'PASS'), (1000, 1200, 'FAIL'),
                                   (1200, 1000, 'FAIL'), (1200, 1200, 'FAIL')):
            with self.subTest(legacy=old, modern=new):
                result = verify_results(SOURCE, comparison(old, new), cases=CASES)
                self.assertEqual(result['status'], expected)
                self.assertEqual(result['rows'][0]['expected'], 1000)
                self.assertEqual(result['rows'][0]['legacy_status'], 'PASS' if old == 1000 else 'FAIL')
                self.assertEqual(result['rows'][0]['modern_status'], 'PASS' if new == 1000 else 'FAIL')

    def test_unknown_identifier_has_no_approved_expectation(self):
        result = verify_results([('UNKNOWN', 'Synthetic', 12, 2, 100)],
                                [{'id': 'UNKNOWN', 'legacy': 1000, 'modern': 1000}], cases=CASES)
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(result['rows'][0]['code'], 'MISSING_EXPECTATION')
        self.assertIsNone(result['rows'][0]['expected'])

    def test_changed_calculation_inputs_cannot_reuse_an_old_expectation(self):
        for index, value in ((2, 13), (3, 0), (4, 101)):
            with self.subTest(field=index):
                row = list(SOURCE[0])
                row[index] = value
                result = verify_results([row], comparison(), cases=CASES)
                self.assertEqual(result['status'], 'FAIL')
                self.assertEqual(result['rows'][0]['code'], 'INPUT_MISMATCH')
                self.assertIsNone(result['rows'][0]['expected'])

    def test_equivalent_decimal_representations_and_descriptive_name_do_not_change_inputs(self):
        result = verify_results([('F-001', 'Renamed synthetic stand', Decimal('12.0'), '2.00', 100)],
                                comparison(), cases=CASES)
        self.assertEqual(result['status'], 'PASS')

    def test_missing_and_invalid_reference_catalogues_cannot_pass(self):
        for cases in ([], CASES * 2, [{'id': 'F-001'}], [{**CASES[0], 'expected': 'NaN'}]):
            with self.subTest(cases=cases):
                self.assertEqual(verify_results(SOURCE, comparison(), cases=cases)['status'], 'UNAVAILABLE')

    def test_result_coverage_and_duplicate_ids_are_checked_before_indexing(self):
        for rows in ([], comparison() * 2, [{'id': 'OTHER', 'legacy': 1000, 'modern': 1000}]):
            with self.subTest(rows=rows):
                self.assertEqual(verify_results(SOURCE, rows, cases=CASES)['status'], 'FAIL')

    def test_non_finite_or_missing_actual_values_cannot_pass(self):
        for value in (None, 'NaN', float('inf'), True):
            with self.subTest(value=value):
                rows = [{'id': 'F-001', 'legacy': value, 'modern': 1000}]
                self.assertEqual(verify_results(SOURCE, rows, cases=CASES)['status'], 'FAIL')

    def test_accepted_decimal_demonstration_remains_supported(self):
        result = verify_results([('F-DEC', 'Synthetic', Decimal('0.3'), Decimal('0.1'), Decimal('3'))],
                                [{'id': 'F-DEC', 'legacy': '0.6', 'modern': '0.6'}])
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['rows'][0]['expected'], '0.6')

    def test_invalid_source_is_not_silently_indexed(self):
        for source in ([], SOURCE * 2, [('', 'Synthetic', 12, 2, 100)]):
            with self.subTest(source=source):
                self.assertEqual(verify_results(source, comparison(), cases=CASES)['status'], 'FAIL')
