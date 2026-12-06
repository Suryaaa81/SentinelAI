# Evidence investigation

Engine.investigate claims an incident, reads up to 30 linked anomalous observations, selects recent supporting messages and metrics, checks the service dependency map, and ranks up to three relevant playbooks. It records request IDs, trace IDs, origin, source lines, elapsed time and a review state. A lookup with no qualifying candidates returns Inconclusive. Unexpected failures produce a Failed state with an error type in the audit record.

playbooks.search combines weighted keyword overlap with cosine similarity over sparse TF-IDF vectors. The current retrieval corpus is the curated playbook map. This method shares its vocabulary with the fault generator. Citations point to the checked-in handling advice in sentinel/playbooks.py.

Optional Ollama reranking uses SENTINEL_OLLAMA_MODEL and a fixed local endpoint. Model output can only reorder candidate IDs that match the evidence. The service keeps its heuristic ranking on provider failure. Arbitrary source ingestion is outside the current implementation. Candidates are suggested mechanisms suitable for review. Route-specific or service-specific causal inference requires richer evidence. Comparison to normal telemetry and contradictory evidence collection are extension points.
