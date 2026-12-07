"""HTTP regressions: supplied storage schema and existing REQ-01/REQ-02."""
from contextlib import closing
from decimal import Decimal
import json
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import create_server, records

class AuditApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "audit.sqlite3"
        self.server = create_server(port=0, audit_db=self.path)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server)
        self.base = "http://127.0.0.1:" + str(self.server.server_address[1])

    def stop_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request(self, path, method="GET"):
        try:
            response = urlopen(Request(self.base + path, method=method), timeout=5)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def test_REQ_01_existing_response_and_persistent_history(self):
        status, rows = self.request("/api/audit")
        self.assertEqual(status, 200)
        self.assertEqual([(r["id"], r["legacy"], r["modern"], r["delta"]) for r in rows],
                         [("F-001", 1000, 1200, 200), ("F-002", 960, 960, 0),
                          ("F-003", 0, 400, 400)])
        status, history = self.request("/api/audit-history")
        self.assertEqual(status, 200)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["event_type"], "Audit comparison")
        self.assertEqual(history[0]["status"], "FAILED")
        self.assertEqual(history[0]["requirement_ids"], ["REQ-01"])
        self.assertIn("F-001", json.dumps(history[0]["findings"]))
        self.assertEqual(history[0]["actor"], "anonymous-demo")
        self.assertEqual(len(history[0]["dataset_hash"]), 64)
        self.assertTrue(history[0]["timestamp_utc"].endswith("Z"))
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT status FROM audit_events").fetchall(),
                             [("FAILED",)])
        # Reading the history must not create additional events.
        self.assertEqual(len(self.request("/api/audit-history")[1]), 1)

    def test_REQ_02_server_rejects_direct_approval_with_defects(self):
        status, result = self.request("/api/approve", "POST")
        self.assertEqual(status, 409)
        self.assertFalse(result["approved"])
        self.assertEqual(self.request("/api/audit-history")[1][0]["status"], "REJECTED")

    def test_REQ_02_server_rechecks_data_before_approving(self):
        self.server.fixed = True
        status, result = self.request("/api/approve", "POST")
        self.assertEqual(status, 200)
        self.assertTrue(result["approved"])
        event = self.request("/api/audit-history")[1][0]
        self.assertEqual(event["status"], "APPROVED")
        self.assertEqual(event["event_type"], "Approval requested")

    def test_duplicate_identifiers_are_rejected_before_dictionary_conversion(self):
        duplicate = [("F-001", "Synthetic", 12, 2, 100),
                     ("F-001", "Synthetic duplicate", 8, 0, 120)]
        with patch("app.SEED", duplicate):
            with self.assertRaisesRegex(ValueError, "Duplicate ID F-001"):
                records("legacy")
            status, result = self.request("/api/approve", "POST")
        self.assertEqual(status, 409)
        self.assertFalse(result["approved"])
        event = self.request("/api/audit-history")[1][0]
        self.assertEqual(event["status"], "REJECTED")
        self.assertIn("Duplicate ID F-001", json.dumps(event["findings"]))

    def test_storage_failure_does_not_report_successful_approval(self):
        self.server.fixed = True
        with patch("app.write_event", side_effect=sqlite3.OperationalError("disk unavailable")):
            status, result = self.request("/api/approve", "POST")
        self.assertEqual(status, 503)
        self.assertFalse(result["approved"])

    def test_local_ui_assets_are_served_with_correct_content_types(self):
        for path, content_type in (
            ("/static/styles.css", "text/css"),
            ("/static/app.js", "text/javascript"),
            ("/static/forest-hero.png", "image/png"),
        ):
            with self.subTest(path=path):
                with urlopen(self.base + path, timeout=5) as response:
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.headers.get_content_type(), content_type)
                    body = response.read()
                    self.assertTrue(body)
                    if content_type == "image/png":
                        self.assertTrue(body.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_static_routes_do_not_expose_source_or_database(self):
        for path in ("/static/../app.py", "/static/%2e%2e/app.py",
                     "/static/../data/forestqa.db", "/static/missing.css"):
            with self.subTest(path=path):
                with self.assertRaises(HTTPError) as error:
                    urlopen(self.base + path, timeout=5)
                self.assertEqual(error.exception.code, 404)

    def assert_rejection_is_persisted(self, result, message):
        """The response must identify an already committed REQ-02 decision."""
        self.assertFalse(result["approved"])
        self.assertIn(message, json.dumps(result["findings"]))
        status, history = self.request("/api/audit-history")
        self.assertEqual(status, 200)
        event = next(event for event in history if event["event_id"] == result["event_id"])
        self.assertEqual(event["status"], "REJECTED")
        self.assertEqual(event["event_type"], "Approval requested")
        self.assertEqual(event["requirement_ids"], ["REQ-02"])
        self.assertEqual(event["findings"], result["findings"])
        # An independent connection proves the event committed before the response.
        with closing(sqlite3.connect(self.path)) as db:
            stored = db.execute(
                "SELECT status, findings_json FROM audit_events WHERE event_id = ?",
                (result["event_id"],),
            ).fetchone()
        self.assertEqual(stored[0], "REJECTED")
        self.assertEqual(json.loads(stored[1]), result["findings"])
        return event

    def test_REQ_02_empty_dataset_approval_is_rejected_and_persisted(self):
        self.server.fixed = True
        with patch("app.SEED", []):
            status, result = self.request("/api/approve", "POST")
        self.assertEqual(status, 409)
        self.assert_rejection_is_persisted(result, "Dataset is empty")

    def test_REQ_02_missing_identifier_approval_is_rejected_and_persisted(self):
        self.server.fixed = True
        for identifier in (None, "", "   "):
            with self.subTest(identifier=identifier):
                rows = [(identifier, "Synthetic", 12, 2, 100)]
                with patch("app.SEED", rows):
                    status, result = self.request("/api/approve", "POST")
                self.assertEqual(status, 409)
                self.assert_rejection_is_persisted(result, "Missing ID")
        history = self.request("/api/audit-history")[1]
        self.assertEqual(len(history), 3)
        self.assertEqual(len({event["event_id"] for event in history}), 3)

    def test_REQ_02_approval_revalidates_dataset_changed_after_review(self):
        self.server.fixed = True
        status, comparison = self.request("/api/audit")
        self.assertEqual(status, 200)
        self.assertEqual([row["status"] for row in comparison], ["PASS"] * 3)
        review = self.request("/api/audit-history")[1][0]
        self.assertEqual(review["status"], "PASSED")

        # A previous passing review cannot authorize a now-empty dataset.
        with patch("app.SEED", []):
            status, result = self.request("/api/approve", "POST")
        self.assertEqual(status, 409)
        rejection = self.assert_rejection_is_persisted(result, "Dataset is empty")
        self.assertNotEqual(review["dataset_hash"], rejection["dataset_hash"])
        history = self.request("/api/audit-history")[1]
        self.assertEqual([event["status"] for event in history], ["REJECTED", "PASSED"])
        self.assertEqual(history[1], review)

    def test_REQ_02_approval_recomputes_discrepancies_after_review(self):
        # REQ-01: (12 - 0) * 100 = 1200 before review; after protection
        # changes, (12 - 2) * 100 = 1000. BUG-001 still returns 1200.
        with patch("app.SEED", [("F-001", "Synthetic", 12, 0, 100)]):
            status, comparison = self.request("/api/audit")
        self.assertEqual(status, 200)
        self.assertEqual(
            [(row["legacy"], row["modern"], row["delta"], row["status"]) for row in comparison],
            [(1200, 1200, 0, "PASS")],
        )
        review = self.request("/api/audit-history")[1][0]
        self.assertEqual(review["status"], "PASSED")

        with patch("app.SEED", [("F-001", "Synthetic", 12, 2, 100)]):
            status, result = self.request("/api/approve", "POST")
        self.assertEqual(status, 409)
        rejection = self.assert_rejection_is_persisted(result, "F-001: difference 200")
        self.assertNotEqual(review["dataset_hash"], rejection["dataset_hash"])
        history = self.request("/api/audit-history")[1]
        self.assertEqual([event["status"] for event in history], ["REJECTED", "PASSED"])
        self.assertEqual(history[1], review)


    def test_non_finite_approval_rejections_are_persisted_for_all_numeric_fields(self):
        self.server.fixed = True
        values = [float('nan'), float('inf'), float('-inf'), 'NaN', 'Infinity', '-Infinity',
                  Decimal('NaN'), Decimal('sNaN'), Decimal('Infinity'), Decimal('-Infinity')]
        for index in (2, 3, 4):
            for value in values:
                with self.subTest(field=index, value=str(value), kind=type(value).__name__):
                    row = ['F-001', 'Synthetic', 12, 2, 100]
                    row[index] = value
                    with patch('app.SEED', [row]):
                        status, result = self.request('/api/approve', 'POST')
                    self.assertEqual(status, 409)
                    self.assert_rejection_is_persisted(result, 'Non-finite numeric value for F-001')
        self.assertEqual(len(self.request('/api/audit-history')[1]), 30)

    def test_non_finite_audit_comparison_rejections_are_persisted(self):
        for token in ('nan', 'inf', '-inf'):
            with self.subTest(token=token):
                with patch('app.SEED', [('F-001', 'Synthetic', float(token), 2, 100)]):
                    status, result = self.request('/api/audit')
                self.assertEqual(status, 422)
                self.assertEqual(result['error'], 'Non-finite numeric value for F-001')
                event = self.request('/api/audit-history')[1][0]
                self.assertEqual(event['event_id'], result['event_id'])
                self.assertEqual(event['event_type'], 'Dataset validation')
                self.assertEqual(event['status'], 'FAILED')
                self.assertEqual(event['findings'], [{'message': result['error']}])
                with closing(sqlite3.connect(self.path)) as db:
                    stored = db.execute('SELECT status FROM audit_events WHERE event_id = ?',
                                        (result['event_id'],)).fetchone()
                self.assertEqual(stored, ('FAILED',))

    def test_non_finite_rejection_storage_failure_is_reported_without_event(self):
        for path, method in (('/api/approve', 'POST'), ('/api/audit', 'GET')):
            with self.subTest(path=path):
                with patch('app.SEED', [('F-001', 'Synthetic', float('nan'), 2, 100)]), \
                     patch('app.write_event', side_effect=sqlite3.OperationalError('disk unavailable')):
                    status, result = self.request(path, method)
                self.assertEqual(status, 503)
                self.assertEqual(result['error'], 'Audit storage unavailable')
                self.assertNotIn('event_id', result)
                if method == 'POST':
                    self.assertFalse(result['approved'])
        self.assertEqual(self.request('/api/audit-history')[1], [])

    def test_decimal_source_values_preserve_exact_fractional_response(self):
        self.server.fixed = True
        # Existing Decimal identity: (0.3 - 0.1) * 3 = 0.6, no rounding policy.
        with patch('app.SEED', [('F-001', 'Synthetic', Decimal('0.3'), Decimal('0.1'), Decimal('3'))]):
            status, comparison = self.request('/api/audit')
        self.assertEqual(status, 200)
        self.assertEqual([(row['legacy'], row['modern'], row['delta']) for row in comparison],
                         [('0.6', '0.6', 0)])
        self.assertEqual(self.request('/api/audit-history')[1][0]['status'], 'PASSED')


    def test_developer_catalogue_is_read_only_and_json_safe(self):
        status, scenarios = self.request('/api/developer/scenarios')
        self.assertEqual(status, 200)
        self.assertEqual([item['id'] for item in scenarios],
                         ['seeded', 'fixed', 'missing-id', 'duplicate-id', 'nan', 'decimal', 'both-wrong'])
        self.assertEqual(scenarios[4]['inputs'][0]['area'], 'NaN (float)')
        self.assertEqual(self.request('/api/audit-history')[1], [])

    def test_developer_scenarios_use_real_comparison_approval_and_persistence(self):
        expected = [
            ('seeded', 200, 'FAILED', 409, False, [(1000, 1200, 200), (960, 960, 0), (0, 400, 400)]),
            ('fixed', 200, 'PASSED', 200, True, [(1000, 1000, 0), (960, 960, 0), (0, 0, 0)]),
            ('missing-id', 422, 'FAILED', 409, False, []),
            ('duplicate-id', 422, 'FAILED', 409, False, []),
            ('nan', 422, 'FAILED', 409, False, []),
            ('decimal', 200, 'PASSED', 200, True, [('0.6', '0.6', 0)]),
        ]
        for scenario, audit_code, audit_status, approval_code, approved, values in expected:
            with self.subTest(scenario=scenario):
                code, result = self.request('/api/developer/' + scenario + '/audit', 'POST')
                self.assertEqual(code, audit_code)
                self.assertEqual(result['scenario_id'], scenario)
                self.assertEqual(result['status'], audit_status)
                self.assertEqual([(r['legacy'], r['modern'], r['delta']) for r in result['comparison']], values)
                code, decision = self.request('/api/developer/' + scenario + '/approve', 'POST')
                self.assertEqual(code, approval_code)
                self.assertEqual(decision['approved'], approved)
                self.assertEqual(decision['status'], 'APPROVED' if approved else 'REJECTED')
                self.assertNotEqual(result['event']['event_id'], decision['event']['event_id'])
                for response in (result, decision):
                    event = response['event']
                    stored = next(e for e in self.request('/api/audit-history')[1]
                                  if e['event_id'] == event['event_id'])
                    self.assertEqual(stored, event)
                    self.assertIn('Developer', event['event_type'])
                    self.assertEqual(event['fixture_version'], 'developer-scenarios-v2')
                    self.assertIn(scenario, json.dumps(event['findings']))
                    with closing(sqlite3.connect(self.path)) as db:
                        self.assertEqual(db.execute('SELECT status FROM audit_events WHERE event_id = ?',
                                                    (event['event_id'],)).fetchone(), (response['status'],))

    def test_developer_scenarios_do_not_change_main_data_or_server_mode(self):
        before = self.request('/api/v2')
        self.request('/api/developer/fixed/approve', 'POST')
        self.request('/api/developer/nan/audit', 'POST')
        self.assertEqual(self.request('/api/v2'), before)
        self.assertFalse(self.server.fixed)
        self.server.fixed = True
        self.request('/api/developer/seeded/approve', 'POST')
        self.assertEqual([row['harvestable'] for row in self.request('/api/v2')[1]], [1000, 960, 0])

    def test_developer_rejects_unknown_scenarios_and_client_supplied_results(self):
        for route in ('/api/developer/unknown/audit', '/api/developer/fixed/unknown'):
            with self.subTest(route=route):
                status, result = self.request(route, 'POST')
                self.assertEqual(status, 404)
                self.assertIn('error', result)
        forged = Request(self.base + '/api/developer/seeded/approve',
                         data=b'{"approved":true,"fixed":true,"comparison":[{"status":"PASS"}]}',
                         headers={'Content-Type': 'application/json'}, method='POST')
        with self.assertRaises(HTTPError) as response:
            urlopen(forged, timeout=5)
        self.assertEqual(response.exception.code, 400)
        response.exception.close()
        self.assertEqual(self.request('/api/audit-history')[1], [])

    def test_developer_storage_failure_never_claims_a_committed_event(self):
        for action in ('audit', 'approve'):
            with self.subTest(action=action):
                with patch('app.write_event', side_effect=sqlite3.OperationalError('unavailable')):
                    status, result = self.request('/api/developer/fixed/' + action, 'POST')
                self.assertEqual(status, 503)
                self.assertFalse(result.get('approved', False))
                self.assertNotIn('event', result)
        self.assertEqual(self.request('/api/audit-history')[1], [])


    def test_REQ_01_shared_wrong_calculation_cannot_be_approved(self):
        self.server.fixed = True
        def shared_wrong(area, protected, density, **kwargs):
            return Decimal(str(area)) * Decimal(str(density))
        with patch('forestqa.business_rules.harvestable_volume', side_effect=shared_wrong):
            # The compatibility endpoint continues to describe ERP agreement only.
            status, old_rows = self.request('/api/audit')
            self.assertEqual(status, 200)
            self.assertEqual([r['status'] for r in old_rows], ['PASS'] * 3)
            status, verification = self.request('/api/verification')
            self.assertEqual(status, 200)
            self.assertFalse(verification['approval_allowed'])
            self.assertEqual(verification['status'], 'FAILED')
            self.assertEqual(verification['verification']['status'], 'FAIL')
            self.assertEqual([r['expected'] for r in verification['verification']['rows']], [1000, 960, 0])
            status, decision = self.request('/api/approve', 'POST')
        self.assertEqual(status, 409)
        self.assert_rejection_is_persisted(decision, 'Independent verification failed for F-001')

    def test_REQ_02_missing_or_stale_reference_blocks_approval(self):
        self.server.fixed = True
        for row, message in ((('UNKNOWN', 'Synthetic', 12, 2, 100), 'No approved expectation for UNKNOWN'),
                             (('F-001', 'Synthetic', 13, 2, 100), 'Oracle input mismatch for F-001')):
            with self.subTest(row=row), patch('app.SEED', [row]):
                status, decision = self.request('/api/approve', 'POST')
                self.assertEqual(status, 409)
                self.assert_rejection_is_persisted(decision, message)

    def test_REQ_02_unavailable_or_unexecuted_oracle_cannot_authorize(self):
        self.server.fixed = True
        for replacement in ({'status': 'UNAVAILABLE', 'rows': [], 'findings': [], 'version': 'test'},
                            {'status': 'NOT_RUN', 'rows': [], 'findings': [], 'version': 'test'}):
            with self.subTest(status=replacement['status']), patch('app.verify_results', return_value=replacement):
                status, decision = self.request('/api/approve', 'POST')
                self.assertEqual(status, 409)
                self.assert_rejection_is_persisted(decision, 'Independent verification')

    def test_developer_both_wrong_has_agreement_but_failed_oracle_and_rejected_approval(self):
        for action, expected_status, expected_code in (('audit', 'FAILED', 200), ('approve', 'REJECTED', 409)):
            with self.subTest(action=action):
                status, result = self.request('/api/developer/both-wrong/' + action, 'POST')
                self.assertEqual(status, expected_code)
                self.assertEqual(result['status'], expected_status)
                self.assertEqual([r['status'] for r in result['comparison']], ['PASS'] * 3)
                self.assertEqual([(r['legacy'], r['modern'], r['delta']) for r in result['comparison']],
                                 [(1200, 1200, 0), (960, 960, 0), (400, 400, 0)])
                self.assertEqual(result['verification']['status'], 'FAIL')
                event = self.request('/api/audit-history')[1][0]
                self.assertEqual(event, result['event'])
                self.assertIn('Independent verification failed', json.dumps(event['findings']))
                self.assertIn('req01-examples-v1', json.dumps(event['findings']))

    def test_fixed_verification_passes_and_storage_failure_is_fail_closed(self):
        self.server.fixed = True
        status, result = self.request('/api/verification')
        self.assertEqual(status, 200)
        self.assertTrue(result['approval_allowed'])
        self.assertEqual(result['verification']['status'], 'PASS')
        with patch('app.write_event', side_effect=sqlite3.OperationalError('unavailable')):
            status, result = self.request('/api/verification')
        self.assertEqual(status, 503)
        self.assertNotIn('event', result)
