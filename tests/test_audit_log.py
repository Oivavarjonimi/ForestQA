"""Storage contract from the supplied audit_events DDL."""
from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path

from forestqa.audit_log import initialize_database, write_event

COLUMNS = (
    "event_id", "timestamp_utc", "audit_run_id", "correlation_id", "actor",
    "event_type", "status", "requirement_ids", "findings_json", "dataset_hash",
    "fixture_version", "application_version",
)

def synthetic_event(event_id="event-1"):
    return dict(zip(COLUMNS, (
        event_id, "2026-12-05T11:10:02Z", "run-1", "correlation-1", "demo-user",
        "Dataset validation", "FAILED", '["REQ-05"]',
        '[{"message":"Duplicate ID F-001"}]', "synthetic-hash", "synthetic-v1", "0.1.0",
    )))

class AuditStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "nested" / "audit.sqlite3"
        initialize_database(self.path)

    def test_supplied_schema_and_required_columns(self):
        with closing(sqlite3.connect(self.path)) as db:
            columns = db.execute("PRAGMA table_info(audit_events)").fetchall()
        self.assertEqual([row[1] for row in columns], list(COLUMNS))
        self.assertTrue(all(row[2] == "TEXT" and row[3] == 1 for row in columns))
        self.assertEqual([row[1] for row in columns if row[5]], ["event_id"])

    def test_event_survives_reopen_and_reinitialization(self):
        event = synthetic_event()
        write_event(self.path, event)
        initialize_database(self.path)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT * FROM audit_events").fetchone(),
                             tuple(event[column] for column in COLUMNS))

    def test_duplicate_event_is_rejected_without_overwriting(self):
        write_event(self.path, synthetic_event())
        changed = synthetic_event()
        changed["status"] = "PASSED"
        with self.assertRaises(sqlite3.IntegrityError):
            write_event(self.path, changed)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT status FROM audit_events").fetchall(),
                             [("FAILED",)])

    def test_every_column_rejects_null(self):
        for column in COLUMNS:
            with self.subTest(column=column), closing(sqlite3.connect(self.path)) as db:
                event = synthetic_event(column)
                event[column] = None
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("INSERT INTO audit_events VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                               tuple(event[name] for name in COLUMNS))
