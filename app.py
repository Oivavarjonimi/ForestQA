"""Synthetic forestry ERP demo; no Tornator data or systems."""
import argparse
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from forestqa.approval import can_approve
from forestqa.audit_log import DEFAULT_DATABASE, initialize_database, make_event, read_events, write_event
from forestqa.business_rules import make_records
from forestqa.comparison import compare_records
from forestqa.developer import get_scenario, list_scenarios
from forestqa.oracle import ORACLE_VERSION, verify_results

SEED = [('F-001','Koivula',12,2,100),('F-002','Mäntylä',8,0,120),('F-003','Suojametsä',5,5,80)]


# Explicit asset routes prevent arbitrary filesystem access.
STATIC_ASSETS = {
    "/static/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/static/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/static/forest-hero.png": ("forest-hero.png", "image/png"),
}

def records(version, fixed=False):
    """Compatibility entry point used by the original regression tests."""
    return make_records(SEED, version, fixed)


def audit(fixed=False):
    return compare_records(records("legacy"), records("v2", fixed))


def evaluate_dataset(dataset, fixed, shared_defect=False):
    # The explicit developer fault applies the preserved BUG-001 to both adapters.
    legacy = make_records(dataset, "v2" if shared_defect else "legacy")
    modern = make_records(dataset, "v2", fixed and not shared_defect)
    return compare_records(legacy, modern)


def evaluate_and_store(save, default_fixed, approval=False, scenario=None, detailed=False):
    # The decision and its hash use the same server-owned dataset snapshot.
    dataset = list(SEED) if scenario is None else scenario["dataset"]
    fixed = default_fixed if scenario is None else scenario["fixed"]
    needs_verification = approval or detailed or scenario is not None
    verification = {"version": ORACLE_VERSION, "status": "NOT_RUN", "rows": [], "findings": []}
    try:
        if scenario is not None and scenario.get("shared_defect", False):
            comparison = evaluate_dataset(dataset, fixed, shared_defect=True)
        else:
            comparison = evaluate_dataset(dataset, fixed)
        passed = can_approve(comparison)
        if needs_verification:
            verification = verify_results(dataset, comparison)
        findings = [{"message": f'{row["id"]}: difference {row["delta"]}', "id": row["id"]}
                    for row in comparison if row["status"] == "FAIL"]
        if not findings:
            findings = [{"message": "All comparison values match"}]
        event_type = "Approval requested" if approval else "Audit comparison"
        requirements = ["REQ-02"] if approval else ["REQ-01"]
        http_status = 200
    except ValueError as error:
        comparison = []
        passed = False
        findings = [{"message": str(error)}]
        event_type = "Approval requested" if approval else "Dataset validation"
        requirements = ["REQ-02"] if approval else []
        http_status = 422
    if needs_verification:
        passed = passed and verification["status"] == "PASS"
        findings.extend(verification["findings"])
        if not verification["findings"]:
            findings.append({"message": "Independent verification " + verification["status"],
                             "oracle_version": verification["version"], "code": verification["status"]})
    status = ("APPROVED" if passed else "REJECTED") if approval else ("PASSED" if passed else "FAILED")
    if scenario is not None:
        event_type = "Developer approval" if approval else "Developer comparison"
        findings.append({"message": "Developer scenario: " + scenario["id"] + " · " + scenario["title"],
                         "scenario_id": scenario["id"]})
    event = make_event(dataset, event_type, status, requirements, findings)
    if scenario is not None:
        event["fixture_version"] = scenario["fixture_version"]
    # A success response is impossible until the storage backend acknowledges the write.
    save(event)
    if scenario is not None or detailed:
        event_view = dict(event)
        event_view["requirement_ids"] = json.loads(event["requirement_ids"])
        event_view["findings"] = json.loads(event_view.pop("findings_json"))
        response_status = (200 if passed else 409) if approval else http_status
        return response_status, {
            "scenario_id": scenario["id"] if scenario is not None else None, "status": status,
            "approved": passed if approval else None, "approval_allowed": passed,
            "comparison": comparison, "verification": verification, "event": event_view,
        }
    if approval:
        return (200 if passed else 409), {
            "approved": passed, "event_id": event["event_id"], "findings": findings,
            "verification": verification,
        }
    if http_status != 200:
        return http_status, {"error": findings[0]["message"], "event_id": event["event_id"]}
    return 200, comparison


class Handler(BaseHTTPRequestHandler):
    def send_file(self, path, content_type):
        try:
            body = path.read_bytes()
        except FileNotFoundError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def evaluate_and_log(self, approval=False, scenario=None, detailed=False):
        return evaluate_and_store(
            lambda event: write_event(self.server.audit_db, event),
            self.server.fixed, approval, scenario, detailed,
        )

    def do_GET(self):
        try:
            if self.path == "/":
                self.send_file(Path(__file__).with_name("index.html"), "text/html; charset=utf-8")
            elif self.path in STATIC_ASSETS:
                filename, content_type = STATIC_ASSETS[self.path]
                self.send_file(Path(__file__).with_name("static") / filename, content_type)
            elif self.path == "/api/developer/scenarios":
                self.send_json(200, list_scenarios())
            elif self.path == "/api/legacy":
                self.send_json(200, records("legacy"))
            elif self.path == "/api/v2":
                self.send_json(200, records("v2", self.server.fixed))
            elif self.path == "/api/verification":
                self.send_json(*self.evaluate_and_log(detailed=True))
            elif self.path == "/api/audit":
                self.send_json(*self.evaluate_and_log())
            elif self.path == "/api/audit-history":
                self.send_json(200, read_events(self.server.audit_db))
            else:
                self.send_error(404)
        except sqlite3.Error:
            self.send_json(503, {"error": "Audit storage unavailable"})
        except ValueError as error:
            self.send_json(422, {"error": str(error)})

    def developer_request(self):
        parts = self.path.split("/")
        if len(parts) != 5 or parts[4] not in ("audit", "approve"):
            self.send_json(404, {"error": "Unknown developer action"})
            return
        try:
            scenario = get_scenario(parts[3])
        except ValueError as error:
            self.send_json(404, {"error": str(error)})
            return
        # Only the scenario ID and action are accepted; data/results are server-owned.
        if self.headers.get("Content-Length", "0") != "0" or self.headers.get("Transfer-Encoding"):
            self.close_connection = True
            self.send_json(400, {"error": "Developer actions do not accept request data"})
            return
        self.send_json(*self.evaluate_and_log(approval=parts[4] == "approve", scenario=scenario))

    def do_POST(self):
        if self.path != "/api/approve" and not self.path.startswith("/api/developer/"):
            self.send_error(404)
            return
        try:
            # Browser state and request content never determine approval.
            if self.path.startswith("/api/developer/"):
                self.developer_request()
            else:
                self.send_json(*self.evaluate_and_log(approval=True))
        except sqlite3.Error:
            self.send_json(503, {"approved": False, "error": "Audit storage unavailable"})
        except ValueError as error:
            self.send_json(422, {"approved": False, "error": str(error)})


def create_server(port=8000, fixed=False, audit_db=DEFAULT_DATABASE):
    initialize_database(audit_db)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.fixed = fixed
    server.audit_db = Path(audit_db)
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixed", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--audit-db", type=Path, default=DEFAULT_DATABASE)
    args = parser.parse_args()
    server = create_server(args.port, args.fixed, args.audit_db)
    print(f"ForestQA: http://127.0.0.1:{args.port} | fixed={args.fixed} | audit_db={server.audit_db}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
