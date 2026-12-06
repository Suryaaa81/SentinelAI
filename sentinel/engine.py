"""Telemetry, incident lifecycle, and evidence-grounded investigation."""
import json
import os
import random
import time
from uuid import uuid4

from .demo import SCENARIOS, SERVICES, batch, normal
from .model import FEATURES, load, predict, save, train
from .playbooks import search
from .provider import rerank
from .store import Store, event, now, row
from .verification import proposal, verify


def severity(sample):
    if (sample.get("error_rate") or 0) >= .5:
        return "critical"
    if (sample.get("latency_ms") or 0) >= 200:
        return "high"
    return "warning"


class Engine:
    def __init__(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        self.store = Store(directory / "sentinel.db")
        self.model_path = directory / "model.json"
        if not self.model_path.exists():
            rng = random.Random(101)
            save(self.model_path, train([normal(rng) for _ in range(512)]))
        self.model = load(self.model_path)
        self.ollama_model = os.getenv("SENTINEL_OLLAMA_MODEL", "").strip()

    def ingest(self, service, sample, message, trace_id=None, source="demo"):
        if service not in SERVICES or source not in {"demo", "live"}:
            raise ValueError("Unknown service or telemetry source")
        if not isinstance(message, str) or not 1 <= len(message) <= 400:
            raise ValueError("Message must contain 1 to 400 characters")
        if not isinstance(sample, dict) or not sample or set(sample) - set(FEATURES):
            raise ValueError("Supply at least one recognized metric")
        for name, value in sample.items():
            maximum = 1 if name == "error_rate" else 100 if name in {"cpu", "memory"} else 1e9
            if value is not None and (type(value) not in (int, float) or not 0 <= value <= maximum):
                raise ValueError(f"Invalid metric {name}")
        if all(value is None for value in sample.values()):
            raise ValueError("Supply at least one measured value")
        if trace_id is not None and (not isinstance(trace_id, str) or not 1 <= len(trace_id) <= 64):
            raise ValueError("Invalid trace identifier")
        scores = predict(self.model, sample)
        incident_id = None
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if scores["robust_flag"] or scores["forest_flag"]:
                incident = connection.execute(
                    "SELECT id,severity FROM incidents WHERE service=? AND status <> 'Resolved'",
                    (service,)).fetchone()
                if incident:
                    incident_id = incident["id"]
                    priorities = {"warning": 0, "high": 1, "critical": 2}
                    latest_severity = severity(sample)
                    if priorities[latest_severity] > priorities[incident["severity"]]:
                        connection.execute("UPDATE incidents SET severity=? WHERE id=?",
                                           (latest_severity, incident_id))
                        event(connection, incident_id, f"Severity raised to {latest_severity}")
                else:
                    incident_id = connection.execute(
                        "INSERT INTO incidents(service,severity,status,created) VALUES(?,?,?,?)",
                        (service, severity(sample), "Detected", now())).lastrowid
                    event(connection, incident_id, "Anomaly opened incident")
            request_id = uuid4().hex
            connection.execute(
                """INSERT INTO telemetry(created,service,severity,request_id,trace_id,sample,
                    message,source,scores,incident_id) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (now(), service, severity(sample) if incident_id else "info",
                 request_id, trace_id or uuid4().hex, json.dumps(sample), message,
                 source, json.dumps(scores), incident_id))
        return {"request_id": request_id, "incident_id": incident_id, "scores": scores}

    def simulate(self, count, scenario=None, seed=None):
        if type(count) is not int or not 1 <= count <= 40:
            raise ValueError("Count must be between 1 and 40")
        if scenario is not None and (not isinstance(scenario, str) or scenario not in SCENARIOS):
            raise ValueError("Unknown scenario")
        rng = random.Random(seed)
        identifiers = set()
        for _ in range(count):
            trace = uuid4().hex
            for service, sample, message in batch(rng, scenario):
                result = self.ingest(service, sample, message, trace)
                if result["incident_id"]:
                    identifiers.add(result["incident_id"])
        for incident_id in sorted(identifiers):
            self.investigate(incident_id, automatic=True)
        return {"windows": count, "events": count * len(SERVICES), "incidents": sorted(identifiers)}

    def list_incidents(self, status=None, service=None, offset=0, limit=100):
        with self.store.connect() as connection:
            records = connection.execute(
                """SELECT * FROM incidents WHERE (? IS NULL OR status=?)
                   AND (? IS NULL OR service=?) ORDER BY id DESC LIMIT ? OFFSET ?""",
                (status, status, service, service, limit, offset))
            return [row(record) for record in records]

    def telemetry(self, *, service=None, severity=None, incident=None, request=None,
                  since=None, until=None, anomalies=False, offset=0, limit=100):
        with self.store.connect() as connection:
            records = connection.execute(
                """SELECT * FROM telemetry WHERE (? IS NULL OR service=?)
                   AND (? IS NULL OR severity=?) AND (? IS NULL OR incident_id=?)
                   AND (? IS NULL OR request_id=?) AND (? IS NULL OR created>=?)
                   AND (? IS NULL OR created<=?) AND (? = 0 OR incident_id IS NOT NULL)
                   ORDER BY id DESC LIMIT ? OFFSET ?""",
                (service, service, severity, severity, incident, incident, request, request,
                 since, since, until, until, int(anomalies), limit, offset))
            return [row(record) for record in records]

    def overview(self):
        with self.store.connect() as connection:
            counters = connection.execute(
                """SELECT count(*) AS events, count(incident_id) AS anomalies
                   FROM telemetry""").fetchone()
            active = connection.execute(
                "SELECT count(*) FROM incidents WHERE status <> 'Resolved'").fetchone()[0]
            services = {}
            for name, dependencies in SERVICES.items():
                latest = connection.execute(
                    "SELECT * FROM telemetry WHERE service=? ORDER BY id DESC LIMIT 1",
                    (name,)).fetchone()
                services[name] = {"dependencies": dependencies, "latest": row(latest) if latest else None}
        return {**dict(counters), "active": active, "services": services}

    def get_incident(self, identifier):
        with self.store.connect() as connection:
            record = connection.execute("SELECT * FROM incidents WHERE id=?", (identifier,)).fetchone()
            if not record:
                raise LookupError("Incident not found")
            audit = connection.execute(
                "SELECT created,event FROM timeline WHERE incident_id=? ORDER BY id", (identifier,))
            return {**row(record), "timeline": [dict(item) for item in audit]}

    def investigate(self, identifier, *, automatic=False):
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            record = connection.execute("SELECT * FROM incidents WHERE id=?", (identifier,)).fetchone()
            if not record:
                raise LookupError("Incident not found")
            if automatic and record["status"] not in {"Detected", "Awaiting Review", "Failed"}:
                return None
            if record["status"] in {"Resolved", "Investigating", "Testing"}:
                raise ValueError("Incident must be open and idle")
            connection.execute("UPDATE incidents SET status='Investigating' WHERE id=?", (identifier,))
            event(connection, identifier, "Investigation started")
        started = time.perf_counter()
        try:
            logs = self.telemetry(incident=identifier, limit=30)
            latest = logs[0]
            summary = {
                "mode": "Evidence rules and hybrid lexical retrieval",
                "summary": f"Abnormal telemetry for {record['service']}",
                "affected_services": [record["service"]],
                "dependencies": SERVICES[record["service"]],
                "symptoms": latest["sample"],
                "evidence": [{"request_id": entry["request_id"], "trace_id": entry["trace_id"],
                              "message": entry["message"], "source": entry["source"]}
                             for entry in logs[:5]],
                "candidates": [],
                "contradictions": [],
                "verification": ["Repeat a normal window and compare the observed metrics."],
                "limitations": ["Synthetic signals model symptoms of controlled faults."],
            }
            matches = search(latest["message"], 10)
            summary["candidates"] = [match for match in matches
                                      if match["service"] == record["service"] and match["score"] >= .32][:3]
            if self.ollama_model and len(summary["candidates"]) > 1:
                try:
                    summary["candidates"] = rerank(self.ollama_model, latest["message"], summary["candidates"])
                    summary["mode"] = "Evidence rules with Ollama reranking"
                except (OSError, KeyError, TypeError, ValueError) as error:
                    summary["limitations"].append(f"Ollama fallback used ({type(error).__name__}).")
            summary["certainty"] = "Evidence suggests a candidate" if summary["candidates"] else "Inconclusive"
            if summary["candidates"] and summary["candidates"][0]["id"] == "config":
                summary["patch"] = {key: value for key, value in proposal().items() if key != "profile"}
            summary["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 3)
            status = "Awaiting Review"
        except Exception as error:
            summary = {"mode": "Evidence rules", "error": type(error).__name__, "certainty": "Inconclusive"}
            status = "Failed"
        with self.store.connect() as connection:
            connection.execute("UPDATE incidents SET status=?, findings=? WHERE id=?",
                               (status, json.dumps(summary), identifier))
            event(connection, identifier, f"Investigation finished with status {status}")
        return self.get_incident(identifier)

    def review(self, identifier, action):
        if action not in ("resolve", "reopen"):
            raise ValueError("Unknown review action")
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            record = connection.execute("SELECT * FROM incidents WHERE id=?", (identifier,)).fetchone()
            if not record:
                raise LookupError("Incident not found")
            if action == "resolve" and record["status"] in {"Awaiting Review", "Failed"}:
                status = "Resolved"
            elif action == "reopen" and record["status"] == "Resolved":
                duplicate = connection.execute(
                    "SELECT 1 FROM incidents WHERE service=? AND status <> 'Resolved'",
                    (record["service"],)).fetchone()
                if duplicate:
                    raise ValueError("An open incident already exists for this service")
                status = "Awaiting Review"
            else:
                raise ValueError("Transition is unavailable from this state")
            connection.execute("UPDATE incidents SET status=? WHERE id=?", (status, identifier))
            event(connection, identifier, f"Operator set status to {status}")
        return self.get_incident(identifier)

    def validate_patch(self, identifier):
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            record = connection.execute("SELECT * FROM incidents WHERE id=?", (identifier,)).fetchone()
            if not record:
                raise LookupError("Incident not found")
            findings = row(record)["findings"] or {}
            patch = findings.get("patch", {})
            current = proposal()
            if record["status"] != "Awaiting Review" or not patch.get("diff") or patch["diff"] != current["diff"]:
                raise ValueError("The current incident has no matching patch to approve")
            connection.execute("UPDATE incidents SET status='Testing' WHERE id=?", (identifier,))
            event(connection, identifier, "Operator approved validation of the demo fixture patch")
        result = verify(current["profile"])
        findings["patch"]["verification"] = result
        with self.store.connect() as connection:
            connection.execute("UPDATE incidents SET status='Awaiting Review', findings=? WHERE id=?",
                               (json.dumps(findings), identifier))
            event(connection, identifier, "Patch verification " + result["status"].lower())
        return result

    def reset_demo(self):
        with self.store.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if connection.execute("SELECT 1 FROM incidents WHERE status='Investigating'").fetchone():
                raise ValueError("Retry the reset after investigations finish")
            connection.execute("DELETE FROM telemetry WHERE source='demo'")
            # Preserve incidents and their audit trails. Close synthetic-only active records.
            records = connection.execute(
                """SELECT id FROM incidents WHERE status NOT IN ('Resolved', 'Investigating', 'Testing')
                   AND NOT EXISTS (SELECT 1 FROM telemetry WHERE telemetry.incident_id=incidents.id)""")
            for (identifier,) in records.fetchall():
                connection.execute("UPDATE incidents SET status='Resolved' WHERE id=?", (identifier,))
                event(connection, identifier, "Simulation reset")
        return self.overview()

    def order(self, sku, quantity):
        if not isinstance(sku, str) or type(quantity) is not int or not 1 <= quantity <= 20:
            raise ValueError("A SKU and quantity from 1 to 20 are required")
        start = time.perf_counter()
        with self.store.connect() as connection:
            updated = connection.execute(
                "UPDATE products SET quantity=quantity-? WHERE sku=? AND quantity>=?",
                (quantity, sku, quantity))
            if not updated.rowcount:
                raise ValueError("Product unavailable in requested quantity")
            identifier = connection.execute(
                "INSERT INTO orders(sku, quantity, created, payment) VALUES(?,?,?,?)",
                (sku, quantity, now(), "simulated")).lastrowid
        elapsed = round((time.perf_counter() - start) * 1000, 3)
        # Report the real database operation separately from synthetic model windows.
        return {"id": identifier, "sku": sku, "quantity": quantity,
                "payment": "simulated", "duration_ms": elapsed}
