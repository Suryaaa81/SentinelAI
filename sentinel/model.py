"""Dependency-free isolation forest and robust statistical baseline."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from statistics import median

FEATURES = ("latency_ms", "error_rate", "cpu", "memory", "connections")
VERSION = 1


def vector(sample, defaults):
    return [sample.get(name) if sample.get(name) is not None else default
            for name, default in zip(FEATURES, defaults)]


def correction(size):
    if size <= 1:
        return 0
    if size == 2:
        return 1
    return 2 * (math.log(size - 1) + 0.5772156649) - 2 * (size - 1) / size


def tree(rows, depth, rng):
    choices = [(index, min(column), max(column))
               for index, column in enumerate(zip(*rows))
               if min(column) < max(column)]
    if depth == 0 or not choices:
        return len(rows)
    index, low, high = rng.choice(choices)
    cut = low + (high - low) * (1 - rng.random())
    return [index, cut,
            tree([row for row in rows if row[index] < cut], depth - 1, rng),
            tree([row for row in rows if row[index] >= cut], depth - 1, rng)]


def path_length(node, row):
    length = 0
    while isinstance(node, list):
        index, threshold, left, right = node
        node = left if row[index] < threshold else right
        length += 1
    return length + correction(node)


def train(samples, seed=17):
    if len(samples) < 32:
        raise ValueError("At least 32 normal training samples are required")
    centers = [median([sample[name] for sample in samples if sample.get(name) is not None] or [0])
               for name in FEATURES]
    rows = [vector(sample, centers) for sample in samples]
    deviations = [max(median(abs(value - center) for value in column) * 1.4826, floor)
                  for column, center, floor in zip(zip(*rows), centers, (1, .01, 1, 1, 1))]
    rng = random.Random(seed)
    size = min(128, len(rows))
    return {"version": VERSION, "features": list(FEATURES), "seed": seed,
            "training_rows": len(rows), "sample_size": size, "centers": centers,
            "deviations": deviations, "forest_threshold": .61, "robust_threshold": 6,
            "trees": [tree(rng.sample(rows, size), math.ceil(math.log2(size)), rng)
                      for _ in range(64)]}


def predict(model, sample):
    row = vector(sample, model["centers"])
    mean_path = sum(path_length(t, row) for t in model["trees"]) / len(model["trees"])
    forest = 2 ** (-mean_path / correction(model["sample_size"]))
    robust = max(abs(value - center) / spread for value, center, spread in
                 zip(row, model["centers"], model["deviations"]))
    return {"isolation_forest": forest, "robust": robust,
            "forest_flag": forest >= model["forest_threshold"],
            "robust_flag": robust >= model["robust_threshold"]}


def load(path: Path):
    try:
        artifact = json.loads(path.read_text(encoding="utf-8"))
        if artifact["version"] != VERSION or artifact["features"] != list(FEATURES):
            raise ValueError("Model version or features are incompatible")
        predict(artifact, {})
        return artifact
    except (OSError, KeyError, IndexError, TypeError, ValueError, ZeroDivisionError, RecursionError) as error:
        raise ValueError(f"Invalid model artifact at {path}") from error


def save(path: Path, artifact):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(artifact), encoding="utf-8")
    temporary.replace(path)

