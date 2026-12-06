"""Same-origin HTTP API for local single-operator development."""
import base64
import hmac
import json
import logging
import os
import re
import secrets
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .demo import SCENARIOS
from .engine import Engine
from .playbooks import search
from .repository import diff, recent
from .verification import docker_ready

WEB = Path(__file__).parents[1] / "frontend"
BENCHMARK = WEB.parent / "evaluation" / "benchmark.json"
ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


def make_server(address, data, demo, token, *, hosted=False):
    engine = Engine(data)
    basic_header = b"Basic " + base64.b64encode(b"operator:" + token.encode())

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            # Request paths can contain private query parameters.
            logging.info("HTTP request handled")

        def respond(self, status, payload, kind="application/json"):
            body = json.dumps(payload, allow_nan=False).encode() if kind == "application/json" else payload
            self.send_response(status)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            if status == 401 and hosted:
                self.send_header("WWW-Authenticate", 'Basic realm="SentinelAI", charset="UTF-8"')
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

        def body(self):
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 16384 or self.headers.get_content_type() != "application/json":
                raise ValueError("Supply a JSON object of up to 16 KiB")
            content = json.loads(self.rfile.read(size))
            if not isinstance(content, dict):
                raise ValueError("Expected an object")
            return content

        def get(self, path, query):
            def param(name):
                return query.get(name, [None])[0]

            def pagination():
                limit = int(param("limit") or 100)
                offset = int(param("offset") or 0)
                if not 1 <= limit <= 200 or not 0 <= offset <= 1000000:
                    raise ValueError("Invalid pagination")
                return {"limit": limit, "offset": offset}

            if path == "/api/health":
                return {"status": "ok"}
            if path == "/api/ready":
                with engine.store.connect() as connection:
                    connection.execute("SELECT count(*) FROM incidents").fetchone()
                return {"status": "ready"}
            if path == "/api/overview":
                return engine.overview()
            if path == "/api/incidents":
                return engine.list_incidents(param("status"), param("service"), **pagination())
            if path in {"/api/telemetry", "/api/anomalies"}:
                return engine.telemetry(
                    service=param("service"), severity=param("severity"), request=param("request"),
                    incident=int(param("incident")) if param("incident") else None,
                    since=param("since"), until=param("until"),
                    anomalies=path.endswith("anomalies"), **pagination())
            match = re.fullmatch(r"/api/incidents/(\d{1,12})", path)
            if match:
                return engine.get_incident(int(match.group(1)))
            if path == "/api/search":
                return search((param("q") or "")[:300])
            if path == "/api/repository":
                return recent()
            if path == "/api/repository/diff":
                return diff(param("commit") or "")
            if path == "/api/model":
                return {key: value for key, value in engine.model.items() if key != "trees"}
            if path == "/api/evaluation":
                report = data / "evaluation.json"
                if not report.is_file():
                    if not hosted or not BENCHMARK.is_file():
                        return None
                    report = BENCHMARK
                return {key: value for key, value in json.loads(report.read_text(encoding="utf-8")).items()
                        if not key.startswith("raw_")}
            if path == "/api/settings":
                return {"demo_enabled": demo, "hosted": hosted, "storage": "SQLite", "investigation": ("Evidence rules with optional Ollama reranking"
                                          if engine.ollama_model else "Evidence rules"),
                        "scenario_ids": list(SCENARIOS) if demo else [],
                        "isolated_execution": "Available" if docker_ready() else "Unavailable"}
            if path == "/api/products":
                with engine.store.connect() as connection:
                    return [dict(record) for record in connection.execute("SELECT * FROM products ORDER BY sku")]
            raise LookupError("Route not found")

        def post(self, path, payload):
            if path in {"/api/simulate", "/api/reset"} and not demo:
                raise PermissionError("Start the server in demo mode")
            if path == "/api/simulate":
                seed = payload.get("seed")
                if seed is not None and (type(seed) is not int or not 0 <= seed <= 2**32 - 1):
                    raise ValueError("Seed must be an unsigned 32-bit integer")
                return engine.simulate(payload.get("count", 1), payload.get("scenario"), seed)
            if path == "/api/reset":
                return engine.reset_demo()
            if path == "/api/telemetry":
                result = engine.ingest(payload.get("service"), payload.get("metrics"),
                                       payload.get("message"), payload.get("trace_id"), source="live")
                identifier = result["incident_id"]
                if identifier:
                    engine.investigate(identifier, automatic=True)
                return result
            if path == "/api/orders":
                return engine.order(payload.get("sku"), payload.get("quantity"))
            match = re.fullmatch(r"/api/incidents/(\d{1,12})/(investigate|review|validate-patch)", path)
            if match:
                identifier = int(match.group(1))
                if match.group(2) == "investigate":
                    return engine.investigate(identifier)
                if match.group(2) == "validate-patch":
                    if not demo:
                        raise PermissionError("Start the server in demo mode")
                    if payload.get("approved") is not True:
                        raise ValueError("Explicit approval is required")
                    return engine.validate_patch(identifier)
                return engine.review(identifier, payload.get("action"))
            raise LookupError("Route not found")

        def do_GET(self):
            self.dispatch()

        def do_POST(self):
            self.dispatch()

        def dispatch(self):
            self.connection.settimeout(10)
            try:
                url = urlsplit(self.path)
                provided = self.headers.get("Authorization", "").encode()
                hosted_auth = hosted and hmac.compare_digest(provided, basic_header)
                if hosted and not hosted_auth and (self.command != "GET" or url.path not in {"/api/health", "/api/ready"}):
                    if self.command == "POST":
                        self.body()
                    self.respond(401, {"error": "Operator sign-in required"})
                    return
                if self.command == "GET":
                    if url.path in ASSETS:
                        filename, kind = ASSETS[url.path]
                        self.respond(200, (WEB / filename).read_bytes(), kind)
                        return
                    payload = self.get(url.path, parse_qs(url.query, max_num_fields=25))
                else:
                    payload = self.body()
                    if not hosted_auth and not hmac.compare_digest(provided, b"Bearer " + token.encode()):
                        self.respond(401, {"error": "Operator token required"})
                        return
                    payload = self.post(url.path, payload)
                self.respond(200, payload)
            except PermissionError as error:
                self.respond(403, {"error": str(error)})
            except LookupError as error:
                self.respond(404, {"error": str(error)})
            except (ValueError, TypeError) as error:
                self.respond(400, {"error": str(error)})
            except sqlite3.Error:
                logging.exception("Database operation failed")
                self.respond(503, {"error": "Database unavailable"})
            except (ConnectionError, TimeoutError):
                return
            except OSError:
                logging.exception("File operation failed")
                self.respond(500, {"error": "Local file unavailable"})

    return ThreadingHTTPServer(address, Handler)


def run(options):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    token = os.getenv("SENTINEL_TOKEN")
    hosted = os.getenv("SENTINEL_HOSTED") == "1"
    if hosted and (not token or len(token) < 24):
        raise SystemExit("Hosted mode requires SENTINEL_TOKEN with at least 24 characters")
    if not token:
        if options.host != "127.0.0.1":
            raise SystemExit("Set SENTINEL_TOKEN before binding outside loopback")
        token = secrets.token_urlsafe(24)
        print(f"Local operator token: {token}", flush=True)
    with make_server((options.host, options.port), options.data, options.demo, token, hosted=hosted) as server:
        print(f"SentinelAI at http://{options.host}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
