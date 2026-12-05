"""Validate source rows before any identifier-based dictionary conversion."""
from decimal import Decimal, InvalidOperation


def validate_identifiers(identifiers):
    seen = set()
    for identifier in identifiers:
        if not isinstance(identifier, str) or not identifier.strip():
            raise ValueError("Missing ID")
        if identifier in seen:
            raise ValueError(f"Duplicate ID {identifier}")
        seen.add(identifier)
    if not seen:
        raise ValueError("Dataset is empty")


def validate_stands(rows):
    if not isinstance(rows, (list, tuple)):
        raise ValueError("Dataset must be a sequence")
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != 5:
            raise ValueError("Each stand must contain id, name, area, protected and density")
    validate_identifiers(row[0] for row in rows)
    for identifier, name, *numbers in rows:
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Missing name for {identifier}")
        for value in numbers:
            try:
                number = Decimal(str(value))
            except (InvalidOperation, ValueError):
                raise ValueError(f"Invalid numeric value for {identifier}") from None
            if not number.is_finite():
                raise ValueError(f"Non-finite numeric value for {identifier}")
