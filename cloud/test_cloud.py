import io
import json
import os
import unittest
from unittest.mock import patch

import boto3
from botocore.exceptions import ClientError

from cloud import backend
from cloud.serve import aws_invoker
from cloud.simulator import simulation


class CloudTests(unittest.TestCase):
    def setUp(self):
        sim = simulation()
        self.invoke = sim.__enter__()
        self.addCleanup(sim.__exit__, None, None, None)

    def call(self, path, method="GET"):
        result = self.invoke({"method": method, "path": "/api/" + path})
        json.dumps(result, allow_nan=False)
        return result["status"], result["body"]

    def test_seeded(self):
        status, body = self.call("verification")
        self.assertEqual(status, 200)
        self.assertFalse(body["approval_allowed"])
        self.assertEqual([r["delta"] for r in body["comparison"] if r["status"] == "FAIL"], [200, 400])
        self.assertEqual(self.call("approve", "POST")[0], 409)

    def test_fixed_history(self):
        with patch.dict(os.environ, MODE="fixed"):
            self.assertTrue(self.call("verification")[1]["approval_allowed"])
            code, decision = self.call("approve", "POST")
        self.assertEqual(code, 200)
        events = self.call("audit-history")[1]
        self.assertEqual([e["status"] for e in events], ["APPROVED", "PASSED"])
        self.assertEqual(events[0]["event_id"], decision["event_id"])
        self.assertIsInstance(events[0]["findings"], list)

    def test_scenarios(self):
        cases = self.call("developer/scenarios")[1]
        self.assertEqual(len(cases), 7)
        for case in cases:
            with self.subTest(case=case["id"]):
                path = "developer/" + case["id"]
                expected = case["expected"]["approval"]
                audit = self.call(path + "/audit", "POST")[1]
                self.assertEqual(audit["approval_allowed"], expected)
                code, decision = self.call(path + "/approve", "POST")
                self.assertEqual(code, 200 if expected else 409)
                self.assertEqual(decision["approved"], expected)
                if case["id"] == "both-wrong":
                    self.assertTrue(all(r["delta"] == 0 for r in audit["comparison"]))
                    self.assertEqual(audit["verification"]["status"], "FAIL")

    def test_invalid_requests(self):
        self.assertEqual(self.invoke(dict(method="POST", path="/api/approve", fixed=True))["status"], 400)
        self.assertEqual(self.call("developer/bad/audit", "POST")[0], 404)
        self.assertEqual(self.call("approve")[0], 404)
        self.assertEqual(self.call("verification", "DELETE")[0], 405)
        self.assertEqual(self.call("audit-history")[1], [])

    def test_storage_failure(self):
        with patch.dict(os.environ, TABLE_NAME="missing-table", MODE="fixed"), self.assertLogs(level="ERROR"):
            code, result = self.call("approve", "POST")
        self.assertEqual(code, 503)
        self.assertFalse(result["approved"])

    def test_no_overwrite_and_expiry(self):
        table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
        event = self.call("verification")[1]["event"]
        with self.assertRaises(ClientError) as raised:
            backend.save(table, event)
        self.assertEqual(raised.exception.response["Error"]["Code"], "ConditionalCheckFailedException")
        with patch("cloud.backend.time.time", return_value=4102444800):
            self.assertEqual(backend.history(table), [])

    def test_invoke_transport(self):
        with patch("cloud.serve.boto3.client") as client:
            invoke = aws_invoker("demo", "eu-north-1")
            client.return_value.invoke.return_value = {"Payload": io.BytesIO(b'{"status":409}')}
            self.assertEqual(invoke({"method": "POST", "path": "/api/approve"})["status"], 409)
            client.return_value.invoke.return_value = {"FunctionError": "Unhandled"}
            with self.assertRaises(RuntimeError):
                invoke({})
