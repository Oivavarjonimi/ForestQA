"""Storage contract from the supplied audit_events DDL."""
from contextlib import closing
from decimal import Decimal
import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from forestqa.audit_log import initialize_database, make_event, write_event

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


class DatasetEvidenceTests(unittest.TestCase):
    def event_hash(self, dataset):
        return make_event(dataset, "Dataset validation", "FAILED", [], [])['dataset_hash']

    def test_existing_json_dataset_hash_is_preserved(self):
        dataset = [("F-001", "Synthetic", 12, 2, 100)]
        canonical = b'[["F-001","Synthetic",12,2,100]]'
        self.assertEqual(self.event_hash(dataset), hashlib.sha256(canonical).hexdigest())

    def test_non_finite_evidence_is_typed_deterministic_and_distinct(self):
        hashes = []
        for token in ("nan", "inf", "-inf"):
            with self.subTest(token=token):
                dataset = [("F-001", "Synthetic", float(token), 2, 100)]
                # Independent specification of the audit evidence encoding.
                canonical = ('forestqa-input-evidence-v1\n'
                    '["array",[["array",[["str","F-001"],["str","Synthetic"],'
                    '["float","' + token + '"],["int","2"],["int","100"]]]]]')
                actual = self.event_hash(dataset)
                self.assertEqual(actual, hashlib.sha256(canonical.encode('utf-8')).hexdigest())
                self.assertEqual(actual, self.event_hash(dataset))
                self.assertNotEqual(actual, self.event_hash([("F-001", "Synthetic", token, 2, 100)]))
                hashes.append(actual)
        self.assertEqual(len(set(hashes)), 3)

    def test_decimal_evidence_does_not_convert_to_float_or_string_input(self):
        for token in ("0.3", "NaN", "sNaN", "Infinity", "-Infinity"):
            with self.subTest(token=token):
                dataset = [("F-001", "Synthetic", Decimal(token), 0, 3)]
                canonical = ('forestqa-input-evidence-v1\n'
                    '["array",[["array",[["str","F-001"],["str","Synthetic"],'
                    '["decimal","' + token + '"],["int","0"],["int","3"]]]]]')
                actual = self.event_hash(dataset)
                self.assertEqual(actual, hashlib.sha256(canonical.encode('utf-8')).hexdigest())
                self.assertNotEqual(actual, self.event_hash([("F-001", "Synthetic", token, 0, 3)]))

    def test_evidence_tags_cannot_be_impersonated_by_input_values(self):
        # Both inputs need extended encoding. A user-provided tag-like value
        # must remain distinguishable from an actual non-finite float.
        first = [float('nan'), float('inf')]
        second = [["float", "nan"], float('inf')]
        self.assertNotEqual(self.event_hash(first), self.event_hash(second))
