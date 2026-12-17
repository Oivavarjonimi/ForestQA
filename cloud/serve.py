"""Loopback-only UI bridge. Credentials stay in the local Python process."""
import argparse
import json
from http.server import ThreadingHTTPServer
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app import Handler, STATIC_ASSETS

ROOT = Path(__file__).resolve().parents[1]


def aws_invoker(function, region):
    client = boto3.client("lambda", region_name=region,
                          config=Config(retries={"total_max_attempts": 1},
                                        connect_timeout=5, read_timeout=22))

    def invoke(request):
        result = client.invoke(FunctionName=function, InvocationType="RequestResponse",
                               Payload=json.dumps(request).encode())
        if result.get("FunctionError"):
            raise RuntimeError("Lambda execution failed")
        return json.load(result["Payload"])
    return invoke


class Bridge(Handler):
    def dispatch(self):
        address = "127.0.0.1:" + str(self.server.server_port)
        if (self.headers.get("Host") != address
                or self.headers.get("Origin", "http://" + address) != "http://" + address
                or self.headers.get("Sec-Fetch-Site", "none") not in ("same-origin", "none")):
            return self.send_error(403)
        if self.headers.get("Transfer-Encoding") or self.headers.get("Content-Length", "0") != "0":
            return self.send_error(400)
        if self.command == "GET" and self.path == "/":
            html = (ROOT / "index.html").read_text(encoding="utf-8")
            body = html.replace("Itsenäinen QA-demo", self.server.label).replace(
                "ForestQA •", "ForestQA Cloud Edition •").replace(
                "METSÄ-ERP:N LAADUNVARMISTUS", "FORESTQA CLOUD EDITION · " + self.server.label)
            data = body.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(data)
            return
        if self.command == "GET" and self.path in STATIC_ASSETS:
            filename, kind = STATIC_ASSETS[self.path]
            return self.send_file(ROOT / "static" / filename, kind)
        if not self.path.startswith("/api/") or self.headers.get("X-ForestQA") != "1":
            return self.send_error(403)
        try:
            result = self.server.invoke({"method": self.command, "path": self.path})
            self.send_json(result["status"], result["body"])
        except (BotoCoreError, ClientError, RuntimeError, ValueError, KeyError, TypeError) as error:
            print("Invocation failed:", type(error).__name__)
            self.send_json(502, {"approved": False, "error": "Check connection and audit history"})

    do_GET = do_POST = dispatch


def serve(invoke, label, port):
    with ThreadingHTTPServer(("127.0.0.1", port), Bridge) as server:
        server.invoke, server.label = invoke, label
        print(f"http://127.0.0.1:{server.server_port} · {label}", flush=True)
        server.serve_forever()


def main():
    parser = argparse.ArgumentParser()
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--function")
    target.add_argument("--offline", action="store_true")
    parser.add_argument("--region", default="eu-north-1")
    parser.add_argument("--port", type=int, default=8010)
    args = parser.parse_args()
    if args.offline:
        from cloud.simulator import simulation
        with simulation() as invoke:
            serve(invoke, "Paikallinen simulaatio", args.port)
    else:
        serve(aws_invoker(args.function, args.region), "AWS Lambda", args.port)


if __name__ == "__main__":
    main()
