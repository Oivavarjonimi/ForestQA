"""Server-side REQ-02 decision on a freshly computed comparison."""


def can_approve(comparison):
    return bool(comparison) and all(row["status"] == "PASS" for row in comparison)
