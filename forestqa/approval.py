"""Comparison agreement predicate; HTTP approval also requires the independent oracle."""


def can_approve(comparison):
    return bool(comparison) and all(row["status"] == "PASS" for row in comparison)
