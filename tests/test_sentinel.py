from pathlib import Path
from unittest.mock import patch
import base64
import io
import json
import random
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from sentinel.demo import SCENARIOS, normal
from sentinel.engine import Engine, severity
from sentinel.evaluation import evaluate
from sentinel.model import load, predict, save, train
from sentinel.playbooks import search
from sentinel.server import make_server
from sentinel.provider import rerank
from sentinel.verification import validate_profile, verify


class ModelTests(unittest.TestCase):
    def test_training_and_reload(self):
        rng = random.Random(101)
        model = train([normal(rng) for _ in range(512)])
        with tempfile.TemporaryDirectory() as directory:
            artifact = Path(directory) / "model.json"
            save(artifact, model)
            self.assertEqual(predict(model, {}), predict(load(artifact), {}))
            self.assertTrue(predict(load(artifact), {"latency_ms": 400, "error_rate": 1})["robust_flag"])
            artifact.write_text("{")
            with self.assertRaisesRegex(ValueError, "Invalid model artifact"):
                load(artifact)
        with self.assertRaises(ValueError):
            train([])

    def test_evaluation_is_labeled_and_measured(self):
        report = evaluate()
        self.assertEqual(report["events"], 280)
        self.assertEqual(report["anomalous_events"], 50)
        for metrics in report["detection"].values():
            self.assertEqual(sum(metrics["confusion"].values()), 280)
        self.assertGreater(report["retrieval"]["top_1"], report["retrieval"]["service_only_top_1"])

    def test_provider_accepts_only_supplied_ids(self):
        candidates = [{"id": item, "title": item, "text": item} for item in ("one", "two")]

        def response(order):
            payload = {"message": {"content": json.dumps({"order": order})}}
            return lambda *args, **kwargs: io.BytesIO(json.dumps(payload).encode())

        self.assertEqual(rerank("demo", "a log", candidates, response(["two", "one"])), candidates[::-1])
        with self.assertRaises(ValueError):
            rerank("demo", "a log", candidates, response(["two", "third"]))

    def test_retrieval_and_severity(self):
        self.assertEqual(search("Database connection pool saturated")[0]["id"], "db-pool")
        self.assertEqual(search(""), [])
        self.assertEqual(severity({"error_rate": .7}), "critical")
        self.assertEqual(severity({"latency_ms": 200}), "high")
        self.assertEqual(severity({}), "warning")


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.engine = Engine(Path(self.directory.name))

    def test_all_scenarios(self):
        self.assertEqual(self.engine.simulate(5, seed=1)["incidents"], [])
        for scenario in SCENARIOS:
            with self.subTest(scenario=scenario):
                result = self.engine.simulate(2, scenario, seed=2)
                self.assertEqual(len(result["incidents"]), 1)
                identifier = result["incidents"][0]
                incident = self.engine.get_incident(identifier)
                self.assertEqual(incident["status"], "Awaiting Review")
                self.assertEqual(incident["findings"]["candidates"][0]["id"], scenario)
                self.assertEqual(len(self.engine.telemetry(incident=identifier)), 2)
                self.assertEqual(self.engine.reset_demo()["active"], 0)
        self.assertEqual(self.engine.overview()["events"], 0)

    def test_new_evidence_refreshes_open_incident(self):
        first = self.engine.ingest("inventory", {"latency_ms": 220}, "Unknown signal")
        identifier = first["incident_id"]
        self.assertEqual(self.engine.investigate(identifier)["findings"]["certainty"], "Inconclusive")
        self.assertEqual(self.engine.simulate(2, "db-pool", seed=2)["incidents"], [identifier])
        report = self.engine.get_incident(identifier)["findings"]
        self.assertEqual(report["candidates"][0]["id"], "db-pool")

    def test_reopen_and_duplicate_protection(self):
        identifier = self.engine.simulate(1, "timeout", seed=2)["incidents"][0]
        self.assertEqual(self.engine.review(identifier, "resolve")["status"], "Resolved")
        self.assertEqual(self.engine.review(identifier, "reopen")["status"], "Awaiting Review")
        self.engine.review(identifier, "resolve")
        self.engine.simulate(1, "exception", seed=2)
        with self.assertRaises(ValueError):
            self.engine.review(identifier, "reopen")

    def test_live_signal_survives_demo_reset(self):
        live = self.engine.ingest("orders", {"error_rate": .8}, "Unknown issue", source="live")
        findings = self.engine.investigate(live["incident_id"])["findings"]
        self.assertEqual(findings["certainty"], "Inconclusive")
        self.assertEqual(self.engine.reset_demo()["events"], 1)
        self.assertEqual(self.engine.telemetry(request=live["request_id"])[0]["source"], "live")

    def test_patch_requires_approval_and_persists_failure(self):
        result = self.engine.simulate(2, "config", seed=2)
        identifier = result["incidents"][0]
        proposed = self.engine.get_incident(identifier)["findings"]["patch"]
        self.assertIn('+  "mode": "simulated"', proposed["diff"])
        with patch("sentinel.engine.verify", return_value={"status": "Failed", "output": "check failed"}):
            self.assertEqual(self.engine.validate_patch(identifier)["status"], "Failed")
        incident = self.engine.get_incident(identifier)
        self.assertEqual(incident["findings"]["patch"]["verification"]["status"], "Failed")
        self.assertIn("Operator approved", incident["timeline"][-2]["event"])
        with patch("sentinel.verification.docker_ready", return_value=False):
            self.assertEqual(verify("{}")["status"], "Unavailable")
        self.assertEqual(validate_profile({"mode": "simulated"})["mode"], "simulated")
        with self.assertRaises(ValueError):
            validate_profile({"mode": "invalid"})

    def test_validation_and_inventory(self):
        with self.assertRaises(ValueError):
            self.engine.ingest("orders", {"cpu": float("nan")}, "Bad input")
        with self.assertRaises(ValueError):
            self.engine.ingest("orders", {"cpu": None}, "Missing sample")
        with self.assertRaises(ValueError):
            self.engine.simulate(True)
        self.assertEqual(self.engine.order("notebook", 3)["payment"], "simulated")
        with self.assertRaises(ValueError):
            self.engine.order("unknown", 1)
        with self.engine.store.connect() as connection:
            self.assertEqual(connection.execute(
                "SELECT quantity FROM products WHERE sku='notebook'").fetchone()[0], 97)


class HttpTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.server = make_server(("127.0.0.1", 0), Path(directory.name), True, "test-token")
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        worker = threading.Thread(target=self.server.serve_forever)
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, path, payload=None, authorized=True):
        headers = {"Content-Type": "application/json"}
        if authorized:
            headers["Authorization"] = "Bearer test-token"
        data = json.dumps(payload).encode() if payload is not None else None
        with urlopen(Request(self.base + path, data, headers), timeout=5) as response:
            return response.read()

    def test_dashboard_and_end_to_end(self):
        self.assertIn(b"SentinelAI", self.request("/"))
        self.assertIn(b"async function render", self.request("/app.js"))
        self.assertEqual(json.loads(self.request("/api/ready"))["status"], "ready")
        self.assertEqual(json.loads(self.request("/api/simulate", {"count": 5, "seed": 1}))["incidents"], [])
        fault = json.loads(self.request("/api/simulate", {"count": 2, "scenario": "db-pool"}))
        route = f"/api/incidents/{fault['incidents'][0]}"
        incident = json.loads(self.request(route))
        self.assertEqual(incident["findings"]["candidates"][0]["id"], "db-pool")
        self.assertEqual(json.loads(self.request(route + "/review", {"action": "resolve"}))["status"], "Resolved")
        self.assertEqual(json.loads(self.request("/api/reset", {}))["events"], 0)

    def test_invalid_requests(self):
        for path, body, authorized, code in [
            ("/api/simulate", {}, False, 401),
            ("/api/simulate", {"scenario": []}, True, 400),
            ("/api/incidents/999", None, True, 404),
            ("/api/telemetry?limit=999", None, True, 400),
            ("/api/incidents/1/validate-patch", {}, True, 400),
            ("/api/telemetry", {"service": "orders", "metrics": {"error_rate": 2}}, True, 400),
        ]:
            with self.subTest(path=path, code=code):
                with self.assertRaises(HTTPError) as raised:
                    self.request(path, body, authorized)
                self.assertEqual(raised.exception.code, code)



class HostedHttpTests(HttpTests):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.server = make_server(("127.0.0.1", 0), Path(directory.name), True, "test-token", hosted=True)
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        worker = threading.Thread(target=self.server.serve_forever)
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, path, payload=None, authorized=True):
        headers = {"Content-Type": "application/json"}
        if authorized:
            headers["Authorization"] = "Basic " + base64.b64encode(b"operator:test-token").decode()
        data = json.dumps(payload).encode() if payload is not None else None
        with urlopen(Request(self.base + path, data, headers), timeout=5) as response:
            return response.read()

    def test_hosted_auth(self):
        self.assertEqual(json.loads(self.request("/api/ready", authorized=False))["status"], "ready")
        for path in ("/", "/api/telemetry"):
            with self.subTest(path=path):
                with self.assertRaises(HTTPError) as raised:
                    self.request(path, authorized=False)
                self.assertEqual(raised.exception.code, 401)
                self.assertIn("Basic", raised.exception.headers["WWW-Authenticate"])
        self.assertTrue(json.loads(self.request("/api/settings"))["hosted"])
        self.assertEqual(json.loads(self.request("/api/evaluation"))["events"], 280)

if __name__ == "__main__":
    unittest.main()
