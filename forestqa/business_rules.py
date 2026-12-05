"""REQ-01 calculations, including the deliberately seeded v2 defect."""
from decimal import Decimal

from .validation import validate_stands


def harvestable_volume(area, protected, density, *, seeded_defect=False):
    area, protected, density = (Decimal(str(value)) for value in (area, protected, density))
    # BUG-001 is intentional: the default v2 ignores protected area.
    effective_area = area if seeded_defect else area - protected
    return effective_area * density


def json_number(value):
    """Preserve existing integer responses; encode fractional Decimals losslessly."""
    value = Decimal(str(value))
    return int(value) if value == value.to_integral_value() else str(value)


def make_records(rows, version, fixed=False):
    validate_stands(rows)
    result = []
    for identifier, name, area, protected, density in sorted(rows, key=lambda row: row[0]):
        result.append({
            "id": identifier, "name": name,
            "area": json_number(area), "protected": json_number(protected),
            "density": json_number(density),
            "harvestable": json_number(harvestable_volume(
                area, protected, density, seeded_defect=version != "legacy" and not fixed)),
        })
    return result
