"""Find known operational procedures with keyword and vector ranking."""
import math
import re
from collections import Counter
from pathlib import Path

from .demo import SCENARIOS

ACTIONS = {
    "db-pool": "Inspect connection lifetimes and bound concurrent pool acquisition.",
    "slow-query": "Inspect the product query plan and verify its indexes against the filter.",
    "timeout": "Measure time spent in each order dependency and review deadline propagation.",
    "cpu": "Profile order processing and compare work per request against the baseline.",
    "memory": "Compare catalog allocation profiles and check cache size limits.",
    "config": "Restore the expected simulated payment mode and test configuration parsing.",
    "dependency": "Check payment dependency health and verify bounded retry behavior.",
    "http-errors": "Check upstream gateway health and compare error counts by endpoint.",
    "exception": "Inspect the order exception type and cover the failing input with a regression test.",
    "latency": "Break down inventory latency by dependency and compare with a normal window.",
}


def tokens(value):
    return re.findall(r"[a-z0-9]+", value.lower())


def corpus():
    for key, (service, message, cause, _) in SCENARIOS.items():
        yield {"id": key, "service": service, "title": cause,
               "source": f"sentinel/playbooks.py#L{source_line(key)}",
               "text": f"{message}. {ACTIONS[key]}", "action": ACTIONS[key]}


def source_line(key):
    for number, line in enumerate(Path(__file__).read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith(f'"{key}":'):
            return number
    raise ValueError("Missing playbook source")


def search(query, limit=5):
    entries = list(corpus())
    documents = [Counter(tokens(entry["text"] + " " + entry["service"])) for entry in entries]
    query_counts = Counter(tokens(query))
    frequencies = Counter(word for doc in documents for word in doc)

    def weights(counts):
        return {word: (1 + math.log(count)) * math.log(1 + len(documents) / (1 + frequencies[word]))
                for word, count in counts.items()}

    query_vector = weights(query_counts)
    query_norm = math.hypot(*query_vector.values())
    matches = []
    for entry, counts in zip(entries, documents):
        overlap = counts.keys() & query_counts.keys()
        if not overlap:
            continue
        doc_vector = weights(counts)
        cosine = sum(query_vector[w] * doc_vector[w] for w in overlap) / (
            query_norm * math.hypot(*doc_vector.values()))
        keyword = len(overlap) / len(query_counts)
        matches.append({**entry, "score": round(.7 * cosine + .3 * keyword, 5)})
    return sorted(matches, key=lambda entry: (-entry["score"], entry["id"]))[:limit]

