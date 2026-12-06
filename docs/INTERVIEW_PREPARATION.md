# Interview preparation

Treat these sample answers as starting points. Reproduce the demo and explain an unfamiliar failure without reading them verbatim.

**30 seconds**

SentinelAI is a local reliability lab. It generates controlled commerce signals, uses classical anomaly detection to create an incident, and retrieves playbooks with evidence an operator can review.

**60 seconds**

The Python API validates and stores five measured features or explicitly synthetic values. Anomaly scoring combines a robust threshold with an Isolation Forest. A transaction deduplicates incidents by service, and the investigator links logs, metrics and cited remediation. A static threshold beat the forest in this synthetic benchmark, which is a practical lesson in evaluation design.

**Two minutes**

Walk from the demo batch through model.vector, Engine.ingest, the open-incident index, and Engine.investigate. Show how the retrieval score combines shared terms and TF-IDF cosine. Explain the constrained local LLM interface and the tested heuristic fallback. Explain why the patch validator needs a Docker daemon and what passing a fixture-only check establishes.

**Five-minute demonstration**

Show an empty evaluation or overview only briefly. Load the token, generate normal signals, simulate db-pool, filter incidents by inventory and open the evidence. Resolve the incident. Review the measured confusion matrices and one limitation. Use any remaining time to demonstrate the config fixture diff and Docker availability state.

**Architecture follow-ups**

How would you distinguish a regression from a dependency outage with overlapping signals? What would you index before enabling 30-day history? How would you verify worker idempotency after a crash? What additional cases would make the benchmark a meaningful detector comparison?

## Python and runtime

1. **Why does the project use Python 3.12?** The available runtime could run the standard-library HTTP server, SQLite, test suite and model without installing packages.
2. **What does demo.batch yield?** One tuple containing service, metrics and message per logical service.
3. **Why pass a Random instance?** It isolates the generator state and makes training and evaluation reproducible.
4. **What does Store.connect decorate?** A generator function with contextmanager. It yields a connection and closes it in finally.
5. **Where is inheritance used?** The HTTP handler subclasses BaseHTTPRequestHandler and implements do_GET and do_POST.
6. **Is the backend asynchronous?** It uses a thread-per-request server and synchronous work inside each handler.
7. **Why is UUID generation outside the model?** Request correlation is independent of feature extraction.
8. **What happens on bad model JSON?** Startup rejects the artifact by raising ValueError with the artifact path.
9. **What does argparse dispatch?** Training, evaluation, serving and a bounded profile validation entry point.
10. **Why keep dependency injection in rerank?** Tests can substitute an opener and verify validation without an Ollama process.

## Backend and API

11. **What distinguishes health from readiness?** Health proves the handler responds. Readiness also queries SQLite.
12. **Which requests require the operator token?** Mutation requests use a Bearer token compared with compare_digest.
13. **How is a token created locally?** The server uses secrets.token_urlsafe when no environment token is supplied and the bind is loopback.
14. **What is a 403 used for?** An authorized client tried to invoke disabled demo controls.
15. **How does the API bound request payloads?** The JSON reader checks content type and validates Content-Length against a 16 KiB bound.
16. **Where are pagination parameters checked?** Handler.get validates limit and offset before passing them to SQL.
17. **Why does demo mode require a flag?** Synthetic workload controls should only run in the explicitly enabled lab.
18. **What is the endpoint for live signal ingestion?** POST /api/telemetry with measured metrics, service and message.
19. **How is provenance assigned?** The live route sets live itself, while Engine.simulate writes demo.
20. **Can a client approve a patch by sending any truthy value?** The route compares approved to the literal Boolean True.

## Database and workflows

21. **What persists when the server restarts?** SQLite data, incident audit records and JSON artifacts in the data directory.
22. **How does SQLite migration versioning work?** The initial migration sets PRAGMA user_version to 1 in the same transaction as the schema.
23. **Which key identifies a product?** The sku text primary key.
24. **How does inventory prevent overselling?** The UPDATE only succeeds when current quantity is at least the order amount.
25. **What keeps checkout atomic?** Stock update and order insert share one connection transaction.
26. **How is incident deduplication enforced?** A partial unique index limits open records to one per service.
27. **Why use BEGIN IMMEDIATE on ingest?** The writer reserves the transaction before reading the active incident and writing the next state.
28. **How does the system handle an escalating signal?** It updates severity only if the new signal has higher precedence and appends a timeline event.
29. **What happens when an investigation raises?** The state becomes Failed, the error type is recorded and the operator can review or rerun it.
30. **What limits reopening an incident?** It must be resolved and its service cannot have a competing open incident.

## Machine learning

31. **Which fields reach the detectors?** Latency, error ratio, CPU, memory and connection count.
32. **Where are missing values imputed?** model.vector substitutes feature training medians.
33. **What is the robust score?** The maximum absolute deviation from a feature median divided by its robust scale.
34. **Why use a minimum deviation scale?** Near-constant features would otherwise produce undefined or excessively large standardized scores.
35. **What does a short isolation path indicate?** Fewer random partitions are required to isolate the observation.
36. **What is stored in a model artifact?** Feature order, version, centers, deviations, trees, sample size and thresholds.
37. **How are thresholds combined at runtime?** A positive from either detector associates the observation with an incident.
38. **What were Isolation Forest precision and recall?** Precision was 0.80, and recall was 0.08 on the recorded 280-row synthetic experiment.
39. **Why do the two simple methods score perfectly?** The generated faults have wide symptom magnitudes and the benchmark normal distribution is bounded.
40. **How would you tune without leakage?** Train on normals, tune on an independent calibration split and report once on held-out data.
41. **How do you compute false positive rate?** Divide false positives by all negative observations.
42. **Why did the benchmark exclude scenario identifiers from X?** Scenario IDs reveal expected labels and do not exist as measurements in real telemetry.

## Retrieval and applied AI

43. **How are playbooks ranked?** Search blends weighted term overlap with TF-IDF cosine similarity.
44. **How are source citations generated?** Each entry references its action line in the checked-in playbook source.
45. **Why is query wording a benchmark limitation?** Generator messages and playbook entries share terms, so matching is comparatively easy.
46. **What is reciprocal rank?** The inverse position of the expected result, or zero if it is missing.
47. **What is the service-only baseline?** Choose the first playbook registered for the affected service. Its recorded top-1 result was 0.40.
48. **What happens to candidates from unrelated services?** The engine filters them before building its report.
49. **What does an inconclusive report mean?** The evidence and retrieval rules did not produce a qualifying candidate.
50. **What can the local model change?** It can reorder already grounded candidates. Documents, candidate IDs and remediation text are fixed by the application.
51. **How does provider failure affect review?** The heuristic order stays in place and the report records that fallback was used.
52. **Why treat logs as untrusted?** External observations can contain prompt injections or HTML-looking text.
53. **What would embeddings add?** They could match paraphrases with less vocabulary overlap. Evaluate against human-written held-out messages before switching.
54. **What is tool calling here?** The application explicitly invokes bounded evidence operations. The LLM response schema permits only ranking IDs.

## Frontend and infrastructure

55. **How does navigation work?** Hash fragments select a page rendering function without a backend asset route for each page.
56. **How are charts drawn?** The page builds an SVG polyline from recorded latency measurements.
57. **How are stale page results prevented?** A render version counter ensures only the latest view replaces main.
58. **Where does the UI keep the operator token?** In one JavaScript variable until page reload.
59. **How is telemetry rendered safely?** Display content uses DOM textContent.
60. **What was the browser regression?** A changed fault could append evidence to an active incident whose stored findings still described earlier signals.
61. **How do narrow tables fit mobile screens?** Scrollable wrappers keep table width from expanding the page grid.
62. **What does Compose persist?** A named volume mounts the configured data directory.
63. **Why does the verifier use --pull=never?** Approval executes only the already built local verifier image.
64. **What prevents verifier network access?** The fixed container command uses --network=none and no host mounts.
65. **How does CI exercise portability?** The workflow defines Windows and Ubuntu jobs for compile checks, tests and evaluation.
66. **How can you rerun browser smoke tests?** Start a fresh demo instance with an evaluation artifact and operator token, then run frontend/tests/smoke.cjs with the matching environment.

## Security, testing and system design

67. **Does a verifier failure resolve the incident?** No. Failed is stored as the patch result and the incident returns to Awaiting Review.
68. **What does patch approval authorize?** Only running a check on the proposed fixture JSON. It does not apply the diff.
69. **What can the local Git integration inspect?** Recent commits and bounded file diffs under configured source paths.
70. **What happens when Git is absent?** Repository inspection produces an empty list.
71. **Where are credentials expected to live?** In local environment configuration kept outside the repository.
72. **What one security change is needed before public exposure?** Authenticate reads and writes behind a TLS proxy and define roles.
73. **Which failures were tested locally?** Malformed requests, a corrupt model artifact, unsupported order inputs, invalid provider output and mocked verifier failure.
74. **What causes SQLite contention?** Writes share a single writer even when WAL allows concurrent reads.
75. **How would you scale investigation work?** Queue jobs with durable claims, bounded retries and evidence IDs, then make workers idempotent.
76. **What happens if a process exits during Testing?** Persisted status may require recovery. Durable claims with a lease would address it.
77. **Can these benchmark scores justify production deployment?** The experiment only measures synthetic cases from a matched generator and curated corpus.
78. **What would you instrument next?** Queue time, request latency, ingestion rejects and incident transition timings with explicit label budgets.
79. **How can you describe AI-assisted implementation honestly?** Name what the assistant generated, what you verified or changed, and demonstrate an independent modification live.
