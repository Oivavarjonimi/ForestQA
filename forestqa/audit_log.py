"""Persistent SQLite audit storage using only the Python standard library."""
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from . import __version__

DEFAULT_DATABASE = Path(__file__).resolve().parent.parent / "data" / "forestqa.db"
FIXTURE_VERSION = "synthetic-stands-v1"
COLUMNS = (
    "event_id", "timestamp_utc", "audit_run_id", "correlation_id", "actor",
    "event_type", "status", "requirement_ids", "findings_json", "dataset_hash",
    "fixture_version", "application_version",
)
SCHEMA = """
CREATE TABLE IF NOT EXISTS audit_events (
    event_id TEXT PRIMARY KEY NOT NULL,
    timestamp_utc TEXT NOT NULL,
    audit_run_id TEXT NOT NULL,
    correlation_id TEXT NOT NULL,
    actor TEXT NOT NULL,
    event_type TEXT NOT NULL,
    status TEXT NOT NULL,
    requirement_ids TEXT NOT NULL,
    findings_json TEXT NOT NULL,
    dataset_hash TEXT NOT NULL,
    fixture_version TEXT NOT NULL,
    application_version TEXT NOT NULL
);
"""


def initialize_database(path=DEFAULT_DATABASE):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.execute(SCHEMA)


def write_event(path, event):
    """Commit before returning; a duplicate ID never overwrites an earlier event."""
    values = tuple(event[column] for column in COLUMNS)
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.execute(
            "INSERT INTO audit_events (" + ",".join(COLUMNS) + ") VALUES ("
            + ",".join("?" for _ in COLUMNS) + ")", values,
        )


def read_events(path, limit=100):
    with closing(sqlite3.connect(path, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute(
            "SELECT * FROM audit_events ORDER BY rowid DESC LIMIT ?", (limit,),
        ).fetchall()
    result = []
    for row in rows:
        event = dict(row)
        event["requirement_ids"] = json.loads(event["requirement_ids"])
        event["findings"] = json.loads(event.pop("findings_json"))
        result.append(event)
    return result


def _typed_evidence(value):
    """Encode input types, never coerce invalid input into business values."""
    if value is None:
        return ["null"]
    if isinstance(value, bool):
        return ["bool", value]
    if isinstance(value, str):
        return ["str", value]
    if isinstance(value, int):
        return ["int", str(value)]
    if isinstance(value, float):
        return ["float", str(value)]
    if isinstance(value, Decimal):
        return ["decimal", str(value)]
    if isinstance(value, (list, tuple)):
        return ["array", [_typed_evidence(item) for item in value]]
    if isinstance(value, dict) and all(isinstance(key, str) for key in value):
        return ["object", [[key, _typed_evidence(value[key])] for key in sorted(value)]]
    raise ValueError("Unsupported audit input type: " + type(value).__name__)


def _dataset_evidence(dataset):
    """Preserve legacy hashes; version the encoding needed for non-JSON numbers."""
    try:
        return json.dumps(dataset, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
    except (ValueError, TypeError):
        # Tag the entire tree so input arrays/objects cannot impersonate a tag.
        # The prefix separates this format from every ordinary JSON document.
        return "forestqa-input-evidence-v1\n" + json.dumps(
            _typed_evidence(dataset), ensure_ascii=False, separators=(",", ":"),
            allow_nan=False,
        )


def make_event(dataset, event_type, status, requirement_ids, findings):
    canonical = _dataset_evidence(dataset)
    return {
        "event_id": str(uuid4()),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z"),
        "audit_run_id": str(uuid4()),
        "correlation_id": str(uuid4()),
        "actor": "anonymous-demo",
        "event_type": event_type,
        "status": status,
        "requirement_ids": json.dumps(requirement_ids),
        "findings_json": json.dumps(findings, ensure_ascii=False),
        "dataset_hash": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "fixture_version": FIXTURE_VERSION,
        "application_version": __version__,
    }
