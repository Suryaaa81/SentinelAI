# Anomaly detection

normal() produces a bounded vector of request latency, error rate, CPU, memory and connection count. model.train learns medians, scaled median absolute deviations, and a forest of 64 trees. Each tree uses a size-128 sample, random split features and split values, with a logarithmic depth cap. Smaller average path lengths raise the isolation score because unusual observations tend to fall into small subtrees quickly.

The robust baseline uses the largest absolute median deviation among the five normalized features. Minimal scale floors keep divide-by-zero and near-constant fields from dominating. The engine raises a signal if either detector clears its threshold. Thresholds are fixed, and their suitability depends on the distribution. This benchmark demonstrates that the forest, at its current threshold and with bounded normal training data, misses many generated faults.

Artifacts use JSON and record a schema version, input order, sample size, training count and seed. Run python -m sentinel train while the server is stopped and restart to load the new artifact. The model uses only metric values. Scenario labels and messages do not enter the prediction function.
