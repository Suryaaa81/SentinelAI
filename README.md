# SentinelAI

**Detect. Investigate. Resolve.**

SentinelAI is a local reliability lab for learning how telemetry becomes an incident and how an operator gathers evidence before resolving it. It includes a small commerce database, ten bounded synthetic fault scenarios, two trained or fitted anomaly detectors, a structured investigation workflow, and a browser console.

## Run locally

Use Python 3.12. The application has no third-party runtime dependencies.

### Windows PowerShell

```powershell
python -m venv .venv
& ./.venv/Scripts/python.exe -m sentinel evaluate
& ./.venv/Scripts/python.exe -m sentinel serve --demo
```

### Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m sentinel evaluate
.venv/bin/python -m sentinel serve --demo
```

Open http://127.0.0.1:8080. Enter the startup token on **Settings**, then open **Simulation lab** and run normal traffic followed by the **db-pool** scenario. Open **Incidents**, select the inventory incident, review its log evidence and playbook citation, then resolve it. **Reset demo telemetry** clears synthetic windows while preserving incident history and ingested live data.

```mermaid
flowchart LR
    Browser --> API[Python HTTP API]
    Demo[Synthetic scenarios] --> Ingest[Telemetry validation]
    API --> Ingest
    Ingest --> Detect[Robust score and Isolation Forest]
    Detect --> DB[(SQLite)]
    DB --> Investigate[Evidence investigation]
    Playbooks --> Investigate
    Investigate --> DB
    DB --> API
    Benchmark --> Report[evaluation.json]
    Report --> API
```

The HTTP and browser workflows run locally without an LLM. An existing local Ollama model can optionally rerank grounded candidates. The config scenario demonstrates a reviewable fixture patch and shows verification availability. The console labels synthetic observations **demo** and externally submitted observations **live**. Checkout data is recorded separately from the synthetic reliability windows.

## Screenshots

![Overview with synthetic telemetry](docs/screenshots/overview.png)

![An investigated inventory incident](docs/screenshots/incident.png)

## Verify and explore

```text
python -m unittest discover -s tests -v
python -m compileall -q sentinel tests
node --check frontend/app.js
python -m sentinel train
python -m sentinel evaluate
```

Open [the API reference](docs/API_REFERENCE.md) for request examples, [evaluation methodology](docs/EVALUATION.md) for measured results, and [the learning curriculum](docs/LEARN_THE_PROJECT.md) for a code-guided walkthrough. [Development status](DEVELOPMENT_STATUS.md) and [the delivery report](FINAL_REPORT.md) list remaining work and verified capabilities.

The local database defaults to `data/`. Override it with `SENTINEL_DATA` or place `--data PATH` before a CLI subcommand. Set `SENTINEL_TOKEN` to configure the operator token. See [deployment](docs/DEPLOYMENT.md) and [security](docs/SECURITY.md) before changing the bind address.
