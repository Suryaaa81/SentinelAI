"""Bounded synthetic fault signals and a simulated commerce workload."""
import json
import random

from .verification import PROFILE, validate_profile

SERVICES = {"catalog": [], "inventory": [], "payment": [],
            "orders": ["catalog", "inventory", "payment"]}

# service, message, engineering explanation, telemetry overrides
SCENARIOS = {
    "db-pool": ("inventory", "Database connection pool saturated", "Connection pool exhaustion", {"connections": 48, "latency_ms": 245}),
    "slow-query": ("catalog", "Product query exceeded expected runtime", "Slow product query", {"latency_ms": 300}),
    "timeout": ("orders", "Order deadline exceeded", "Order API deadline", {"latency_ms": 600, "error_rate": .7}),
    "cpu": ("orders", "Simulated CPU saturation", "CPU saturation", {"cpu": 98, "latency_ms": 200}),
    "memory": ("catalog", "Simulated memory pressure", "Memory pressure", {"memory": 96, "latency_ms": 210}),
    "config": ("payment", "Payment mode configuration invalid", "Invalid payment configuration", {"error_rate": 1}),
    "dependency": ("payment", "Payment dependency unavailable", "Payment dependency outage", {"latency_ms": 400, "error_rate": .9}),
    "http-errors": ("catalog", "HTTP gateway error rate elevated", "Gateway errors", {"error_rate": .8}),
    "exception": ("orders", "Unhandled order processing exception", "Order processing exception", {"error_rate": .9}),
    "latency": ("inventory", "Inventory response latency degraded", "Inventory latency degradation", {"latency_ms": 260}),
}


def normal(rng: random.Random):
    return {"latency_ms": rng.uniform(20, 45), "error_rate": rng.uniform(0, .015),
            "cpu": rng.uniform(10, 28), "memory": rng.uniform(28, 40),
            "connections": rng.randint(2, 6)}


def batch(rng, scenario=None):
    for service in SERVICES:
        sample = normal(rng)
        message = "Synthetic request window completed"
        if scenario and SCENARIOS[scenario][0] == service:
            _, message, _, change = SCENARIOS[scenario]
            if scenario == "config":
                try:
                    validate_profile(json.loads(PROFILE.read_text(encoding="utf-8-sig")))
                except ValueError:
                    pass
                else:
                    yield service, sample, "Payment profile is valid"
                    continue
            for name, value in change.items():
                sample[name] = round(value * rng.uniform(.9, 1), 4)
        yield service, sample, message
