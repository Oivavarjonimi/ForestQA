"""User-authorized developer scenarios; expectations from REQ-01/02 and validation."""
from decimal import Decimal
import math
import unittest
from forestqa.developer import get_scenario, list_scenarios

class DeveloperScenarioTests(unittest.TestCase):
    def test_catalogue_contains_independent_literal_expectations(self):
        scenarios = list_scenarios()
        self.assertEqual([item['id'] for item in scenarios],
                         ['seeded', 'fixed', 'missing-id', 'duplicate-id', 'nan', 'decimal', 'both-wrong'])
        self.assertEqual(scenarios[0]['expected']['values'],
                         [{'id': 'F-001', 'value': '1000'}, {'id': 'F-002', 'value': '960'},
                          {'id': 'F-003', 'value': '0'}])
        self.assertEqual(scenarios[5]['expected']['values'], [{'id': 'F-DEC', 'value': '0.6'}])
        self.assertTrue(all(item['expected']['reason'] for item in scenarios))

    def test_each_request_receives_an_independent_synthetic_dataset(self):
        first = get_scenario('fixed')
        first['dataset'].clear()
        self.assertEqual(len(get_scenario('fixed')['dataset']), 3)
        public = list_scenarios()
        public[0]['expected']['values'].clear()
        self.assertEqual(len(list_scenarios()[0]['expected']['values']), 3)

    def test_numeric_scenarios_exercise_real_float_nan_and_decimal(self):
        self.assertTrue(math.isnan(get_scenario('nan')['dataset'][0][2]))
        self.assertIsInstance(get_scenario('nan')['dataset'][0][2], float)
        self.assertEqual(get_scenario('decimal')['dataset'][0][2:],
                         (Decimal('0.3'), Decimal('0.1'), Decimal('3')))
        with self.assertRaisesRegex(ValueError, 'Unknown developer scenario'):
            get_scenario('unknown')
