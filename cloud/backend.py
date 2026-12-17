"""Private Lambda entry point. The caller selects an action, never a result."""
import json
import logging
import os
import time

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import BotoCoreError, ClientError

from app import evaluate_and_store, get_scenario, list_scenarios, records

PARTITION = "demo"


def save(table, event):
    table.put_item(
        Item={"pk": PARTITION, "sk": event["timestamp_utc"] + "#" + event["event_id"],
              "expires": int(time.time()) + 30 * 86400,
              "payload": json.dumps(event, ensure_ascii=False)},
        ConditionExpression="attribute_not_exists(pk)",
    )


def history(table):
    result = []
    options = dict(KeyConditionExpression=Key("pk").eq(PARTITION),
                   ScanIndexForward=False, ConsistentRead=True)
    while len(result) < 100:
        page = table.query(**options, Limit=100 - len(result))
        for item in page["Items"]:
            if item["expires"] <= time.time():
                continue
            row = json.loads(item["payload"])
            row["requirement_ids"] = json.loads(row["requirement_ids"])
            row["findings"] = json.loads(row.pop("findings_json"))
            result.append(row)
        if "LastEvaluatedKey" not in page:
            break
        options["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    return result


def route(request, table, fixed):
    if (not isinstance(request, dict) or set(request) != {"method", "path"}
            or not all(isinstance(v, str) for v in request.values())):
        return 400, {"error": "Expected method and path only"}
    method, path = request["method"], request["path"]
    scenario = None
    if method == "GET":
        if path == "/api/audit-history":
            return 200, history(table)
        if path == "/api/developer/scenarios":
            return 200, list_scenarios()
        if path in ("/api/legacy", "/api/v2"):
            return 200, records(path.split("/")[-1], fixed)
        if path not in ("/api/audit", "/api/verification"):
            return 404, {"error": "Unknown route"}
    elif method == "POST":
        if path != "/api/approve":
            parts = path.split("/")
            if len(parts) != 5 or parts[:3] != ["", "api", "developer"] or parts[-1] not in ("audit", "approve"):
                return 404, {"error": "Unknown action"}
            try:
                scenario = get_scenario(parts[3])
            except ValueError:
                return 404, {"error": "Unknown scenario"}
    else:
        return 405, {"error": "Unsupported method"}
    return evaluate_and_store(lambda event: save(table, event), fixed,
                              approval=path.endswith("/approve"), scenario=scenario,
                              detailed=path == "/api/verification")


def handler(event, context):
    try:
        table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
        status, body = route(event, table, os.environ.get("MODE") == "fixed")
    except (BotoCoreError, ClientError):
        logging.exception("Audit storage unavailable")
        status, body = 503, {"approved": False, "error": "Audit storage unavailable"}
    return {"status": status, "body": body}
