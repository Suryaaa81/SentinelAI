# SentinelAI delivery report

## Product and repository

SentinelAI is a functional local AIOps lab. The browser console calls a Python HTTP API backed by a versioned SQLite database. Synthetic workload generation and external telemetry ingestion use the same scoring and incident pipeline. The incident workflow records evidence, candidates with playbook citations, corrective actions, and operator decisions. The config scenario produces a reviewable diff for one demo fixture and offers a dedicated Docker verifier when the required local image is available.

| Path | Contents |
| --- | --- |
| sentinel/ | API, CLI, SQLite, commerce, telemetry, ML, investigation, provider and verifier |
| frontend/ | Same-origin browser console and Playwright smoke workflow |
| tests/ | Python unit and HTTP integration tests |
| evaluation/ | Recorded raw synthetic benchmark |
| docs/ | Technical guides, screenshots, curriculum, modification handbook, portfolio and interview material |
| Dockerfile, docker-compose.yml, .github/ | Local container setup and CI definition |

## Installation and operation

From the repository root, use Python 3.12.

```powershell
python -m venv .venv
& ./.venv/Scripts/python.exe -m sentinel evaluate
& ./.venv/Scripts/python.exe -m sentinel serve --demo
```

On Linux, use python3.12 to create the environment and .venv/bin/python to run the two Python module commands. The accessible URLs are http://127.0.0.1:8080, http://127.0.0.1:8080/api/health and http://127.0.0.1:8080/api/ready.

In the browser, enter the startup token in Settings, generate normal traffic, run the db-pool scenario, filter incidents by inventory, open the cited findings, and resolve the incident. Use the config scenario to view the fixture diff. The Compose path and the exact API routes are documented separately. [Deployment](docs/DEPLOYMENT.md) · [API reference](docs/API_REFERENCE.md)

## Recorded results

| Method | Precision | Recall | F1 | False-positive rate |
| --- | ---: | ---: | ---: | ---: |
| Static thresholds | 1.000 | 1.000 | 1.000 | 0.000 |
| Robust deviations | 1.000 | 1.000 | 1.000 | 0.000 |
| Isolation Forest | 0.800 | 0.080 | 0.145 | 0.00435 |

The recorded run used 70 windows, yielding 280 observations with 50 positives. Recall@5, MRR and top-1 retrieval all measured 1.000 against generator messages. The service-only top-1 baseline measured 0.400. The recorded median search time was about 4.60 ms. These measurements describe the synthetic test. The shared generator and playbook vocabulary and wide fault magnitudes make the comparison easy for the static baseline and the retriever. [Raw benchmark](evaluation/benchmark.json) · [Methodology](docs/EVALUATION.md)

## Verification

- Python 3.12.16 virtual environment created. The bundled runtime used --without-pip because the app has no third-party runtime dependencies.
- python -m compileall -q sentinel tests and Node syntax checks on app.js and smoke.cjs passed.
- python -m unittest discover -s tests -v passed 12 tests with zero failures and zero skips. Coverage was not measured.
- Playwright with installed Chrome passed at 1440px and 390px widths. The workflow covered setup token, simulation, incident filtering, evidence, resolution, the latency chart, evaluation rendering, the config patch panel and demo reset.
- docker compose config --quiet passed with an environment-supplied test token. The Docker daemon was unavailable. Image build, isolated container execution and Linux runtime were not exercised. Local Ollama was unavailable, so structured responses and failure handling were exercised through tests. CI is configured and has not run remotely.
- Browser assets are served directly. There is no separate frontend production build. Automated dependency scans and production load tests were not run.

[Overview screenshot](docs/screenshots/overview.png) · [Incident screenshot](docs/screenshots/incident.png)

## Scope, security and resources

I selected the Python standard library, SQLite and vanilla browser JavaScript for a reproducible local setup given the unavailable package index and Docker daemon. The checked environment reported Windows NT build 26300, 16 logical processors, roughly 16 GB available to the runtime heap, and 38 GB free drive space during inspection. Minimum resource requirements and production throughput were not measured. No GPU or paid service is required for the verified workflow.

Read operations assume local trust. Mutations require a token. The proposed verifier uses a fixed local image, read-only filesystem, no network, no host mounts and bounded resources. Additional work includes production authentication, OpenAPI, background processing, source indexing, general observability integrations, retention, interrupted-job recovery and stronger evaluation. The repo uses the Zero-Clause BSD license. [Security](docs/SECURITY.md) · [Development checkpoint](DEVELOPMENT_STATUS.md)

## Portfolio and learning

Resume entry suitable after you can demonstrate the work. **SentinelAI · Python, SQLite, JavaScript, Playwright.** Built an incident reliability lab with a native Isolation Forest, robust anomaly scoring, evidence-cited playbook retrieval and a reproducible 280-observation benchmark. Tested the browser workflow at desktop and mobile widths.

Start with the demo, then trace a window through the engine and database. Reproduce the benchmark, review the limitations and complete one handbook assignment before using the interview answers. [Learning curriculum](docs/LEARN_THE_PROJECT.md) · [Modification handbook](docs/MODIFY_THE_PROJECT.md) · [Interview guide](docs/INTERVIEW_PREPARATION.md) · [Portfolio material](docs/PORTFOLIO.md)
