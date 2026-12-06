# Development status

The local demonstration is integrated and verified on Windows with Python 3.12.16 and Chrome at desktop and mobile widths. Phase 1 used the bundled Python runtime and a virtual environment because the shell's Python alias could not run. The source checkout and Git history are local.

| Phase | Status |
| --- | --- |
| Foundation | Python CLI, SQLite versioned schema, local Git, CI definition |
| Demo and telemetry | SQLite catalog and checkout, four logical services, ten bounded scenarios, bearer-protected telemetry, filterable metrics and logs |
| Machine learning | Robust detector, Isolation Forest, JSON artifacts, 280-observation benchmark |
| Incidents and evidence | Transactional deduplication, severity escalation, timeline, playbook retrieval and human review |
| AI | Optional Ollama reranker with validated IDs and deterministic fallback. Provider protocol tested with injected responses. Live Ollama unverified |
| Patch workflow | One fixture diff, explicit approval, verification result persistence and restricted Docker command. Container execution unverified |
| Frontend | Navigation, charts, filters, settings, simulation, incident workspace and fix panel. Browser smoke test passed |
| Integration and QA | 12 automated tests passed. Compile and JS syntax checks passed. Compose config parsed without starting containers |
| Documentation and learning | Setup, comparisons, screenshots, nine learning modules, 20 modification topics, five unsolved exercises and 79 interview questions |

## Remaining work

- Run the Docker build and verifier on a host with Docker, including negative cases inside the container. Run an actual Ollama model and record provider performance.
- Add independent cases with fault magnitudes overlapping normal traffic, natural-language paraphrases and negative investigation cases. Record detection and investigation latency with end-to-end measurements.
- Add source and documentation ingestion and incremental indexing, beyond the current in-process playbooks, plus service-aware regression ranking.
- Add automatic telemetry retention, crash recovery for Testing and Investigating, background jobs, a production ASGI server, OpenAPI schemas, general rate limiting and authenticated reads before shared deployment.
- Consider PostgreSQL, OpenTelemetry, Prometheus and independently deployed services after the baseline is reproducible. Verify Linux CI and a built container. The frontend uses directly served browser assets and has no React, TypeScript or Vite build.

**Next development action.** On a Docker-enabled machine, run docker compose build, start the native server, trigger the config scenario, and approve its fixture check. Record passing and failing isolated runs before expanding supported patch types.
