"""Compare validated identifier sets without silently losing duplicate rows."""
from decimal import Decimal

from .business_rules import json_number
from .validation import validate_identifiers


def compare_records(legacy, modern):
    validate_identifiers(row.get("id") for row in legacy)
    validate_identifiers(row.get("id") for row in modern)
    old = {row["id"]: row for row in legacy}
    new = {row["id"]: row for row in modern}
    if old.keys() != new.keys():
        raise ValueError("Legacy and modern identifiers do not match")
    findings = []
    for identifier, row in old.items():
        delta = Decimal(str(new[identifier]["harvestable"])) - Decimal(str(row["harvestable"]))
        findings.append({
            "id": identifier, "name": row["name"], "legacy": row["harvestable"],
            "modern": new[identifier]["harvestable"], "delta": json_number(delta),
            "status": "PASS" if delta == 0 else "FAIL",
        })
    return findings
