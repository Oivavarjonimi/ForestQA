"""HTTP regressions: supplied storage schema and existing REQ-01/REQ-02."""
from contextlib import closing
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
