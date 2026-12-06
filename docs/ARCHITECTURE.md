# Architecture

The browser loads static assets and makes same-origin requests to sentinel/server.py. A single Engine validates and persists telemetry, runs inference, and manages incident transitions. SQLite supplies transactions and unique indexes. Playbooks are an in-process read-only index. CLI training and evaluation write JSON artifacts in the selected data directory.

```mermaid
sequenceDiagram
    participant O as Operator
    participant A as HTTP API
    participant E as Engine
    participant D as SQLite
    participant P as Playbooks
    O->>A: Authorized simulation request
    A->>E: Generate bounded signal windows
    E->>D: Score and persist telemetry and incident
    E->>D: Claim investigation and read evidence
    E->>P: Rank candidates using message and service
    E->>D: Save findings and audit event
    A-->>O: Associated incident IDs
    O->>A: Read incident and decide whether to resolve
```

The demo represents catalog, inventory, payment and orders as logical services. They share one process. Checkout reserves inventory and records a simulated payment in a transaction. Scenario signals are generated independently. They model symptom vectors and error messages without introducing failure into the host database, network or CPU.

A request thread performs bounded investigation synchronously. The operator can inspect recorded investigation states through the incident API. If the server process dies during investigation, the persisted state may require recovery logic before operators can retry it.
