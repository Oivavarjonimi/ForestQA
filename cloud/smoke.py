"""Explicit AWS smoke test. Writes two synthetic events."""
import argparse
from cloud.serve import aws_invoker


def check(invoke):
    ids = set()
    for case, code in [("both-wrong", 409), ("fixed", 200)]:
        result = invoke({"method": "POST", "path": f"/api/developer/{case}/approve"})
        if result["status"] != code or result["body"]["approved"] != (code == 200):
            raise RuntimeError(f"Unexpected decision for {case}")
        ids.add(result["body"]["event"]["event_id"])
    history = invoke({"method": "GET", "path": "/api/audit-history"})
    if history["status"] != 200 or len(ids) != 2 or not ids.issubset({e["event_id"] for e in history["body"]}):
        raise RuntimeError("Missing audit events")
    print("PASS: both-wrong rejected, fixed approved, both events persisted")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--function", required=True)
    parser.add_argument("--region", default="eu-north-1")
    args = parser.parse_args()
    check(aws_invoker(args.function, args.region))
