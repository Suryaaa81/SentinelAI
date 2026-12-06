"""SQLite persistence, including an explicit migration version."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

MIGRATION = """
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY, service TEXT NOT NULL, severity TEXT NOT NULL,
    status TEXT NOT NULL, created TEXT NOT NULL, findings TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS one_open_per_service
    ON incidents(service) WHERE status <> 'Resolved';
CREATE TABLE IF NOT EXISTS telemetry (
    id INTEGER PRIMARY KEY, created TEXT NOT NULL, service TEXT NOT NULL,
    severity TEXT NOT NULL, request_id TEXT NOT NULL UNIQUE, trace_id TEXT NOT NULL,
    sample TEXT NOT NULL, message TEXT NOT NULL, source TEXT NOT NULL,
    scores TEXT NOT NULL, incident_id INTEGER REFERENCES incidents(id)
);
CREATE INDEX IF NOT EXISTS telemetry_service_time ON telemetry(service, created);
CREATE INDEX IF NOT EXISTS telemetry_incident ON telemetry(incident_id, id);
CREATE TABLE IF NOT EXISTS timeline (
    id INTEGER PRIMARY KEY, incident_id INTEGER NOT NULL REFERENCES incidents(id),
    created TEXT NOT NULL, event TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS products (
    sku TEXT PRIMARY KEY, name TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK(quantity >= 0)
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY, sku TEXT NOT NULL REFERENCES products(sku),
    quantity INTEGER NOT NULL, created TEXT NOT NULL, payment TEXT NOT NULL
);
INSERT OR IGNORE INTO products VALUES ('notebook', 'Graph notebook', 100),
    ('stand', 'Laptop stand', 60);
PRAGMA user_version = 1;
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Store:
    def __init__(self, path: Path):
        self.path = path
        with self.connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                connection.executescript("BEGIN IMMEDIATE; " + MIGRATION + " COMMIT;")
            elif version != 1:
                raise ValueError(f"Unsupported database version {version}")

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()


def row(record):
    result = dict(record)
    for key in ("findings", "sample", "scores"):
        if result.get(key) is not None:
            result[key] = json.loads(result[key])
    return result


def event(connection, incident_id, description):
    connection.execute("INSERT INTO timeline(incident_id,created,event) VALUES(?,?,?)",
                       (incident_id, now(), description))

