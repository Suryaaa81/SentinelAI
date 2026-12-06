"""Reproducible controlled benchmark with disjoint training and held-out streams."""
import random
import statistics
import time

from .demo import SCENARIOS, batch, normal
from .model import predict, train
from .playbooks import search


def classification(cases, field):
    tp = sum(bool(case["fault"]) and case[field] for case in cases)
    fp = sum(not case["fault"] and case[field] for case in cases)
    fn = sum(bool(case["fault"]) and not case[field] for case in cases)
    tn = len(cases) - tp - fp - fn
    return {"precision": tp / max(1, tp + fp), "recall": tp / max(1, tp + fn),
            "f1": 2 * tp / max(1, 2 * tp + fp + fn),
            "false_positive_rate": fp / max(1, fp + tn),
            "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn}}


def evaluate():
    training_rng = random.Random(101)
    model = train([normal(training_rng) for _ in range(512)])
    rng = random.Random(9201)
    cases = []
    findings = []
    for scenario in [None] * 20 + list(SCENARIOS) * 5:
        for service, metrics, message in batch(rng, scenario):
            truth = scenario if scenario and service == SCENARIOS[scenario][0] else None
            score = predict(model, metrics)
            cases.append({"number": len(cases) + 1, "service": service, "fault": truth, "metrics": metrics,
                          "forest": score["forest_flag"], "robust": score["robust_flag"],
                          "static": metrics["latency_ms"] > 150 or metrics["error_rate"] > .1})
            if truth:
                started = time.perf_counter()
                matches = search(message, 5)
                rank = next((index for index, candidate in enumerate(matches, 1)
                             if candidate["id"] == truth), None)
                findings.append({"fault": truth, "rank": rank,
                                 "service_only_guess": next(key for key, value in SCENARIOS.items()
                                                            if value[0] == service),
                                 "elapsed_ms": (time.perf_counter() - started) * 1000})
    return {"dataset": "Synthetic controlled scenarios", "seed": 9201, "windows": 70,
            "events": len(cases), "anomalous_events": len(findings),
            "detection": {method: classification(cases, method) for method in ("static", "robust", "forest")},
            "retrieval": {"recall_at_5": sum(item["rank"] is not None for item in findings) / len(findings),
                          "mrr": statistics.mean(1 / item["rank"] if item["rank"] else 0 for item in findings),
                          "top_1": statistics.mean(item["rank"] == 1 for item in findings),
                          "top_3": statistics.mean(item["rank"] is not None and item["rank"] <= 3 for item in findings),
                          "service_only_top_1": statistics.mean(item["service_only_guess"] == item["fault"] for item in findings),
                          "median_search_ms": statistics.median(item["elapsed_ms"] for item in findings)},
            "raw_detection": cases, "raw_retrieval": findings}


