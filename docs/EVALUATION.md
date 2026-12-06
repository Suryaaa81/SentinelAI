# Evaluation

Run python -m sentinel evaluate. The CLI writes summary and raw rows to data/evaluation.json. A recorded run is in evaluation/benchmark.json.

An independent PRNG stream generates 512 normal training observations. The evaluation stream uses seed 9201 and produces 70 windows, including five repetitions of each of ten fault scenarios and 20 wholly normal windows. Each generates four service observations. For detection, 50 rows carry a fault label and 230 are negative. For retrieval, rank is computed against the known playbook for each positive row. The service-only baseline chooses the first known playbook for the affected service.

| Detector | True positives | False positives | False negatives | True negatives | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Static | 50 | 0 | 0 | 230 | 1.000 |
| Robust deviation | 50 | 0 | 0 | 230 | 1.000 |
| Isolation Forest | 4 | 1 | 46 | 229 | 0.145 |

Retrieval yielded Recall@5, MRR, top-1 and top-3 of 1.000. The service-only top-1 score was 0.400. Generator messages share wording with playbooks, so this experiment measures known-scenario lookup. The synthetic normal distribution and wide fault magnitudes favor simple thresholds. The live investigation workflow is verified separately in tests. Real detection latency, end-to-end investigation benchmarks and sandbox verification rates remain unmeasured.

To extend the evaluation, add a held-out set of human-written paraphrases and fault magnitudes that overlap with the normal range. Measure per-scenario errors and compare threshold settings on a separate calibration set.
