# Database design

| Table | Purpose |
| --- | --- |
| products | SKU, name and available stock |
| orders | Order quantity, product reference and simulated payment result |
| telemetry | Time, service, severity, request and trace IDs, origin, metric vector, model scores and incident reference |
| incidents | Service, severity, current status and JSON findings |
| timeline | Ordered status changes and investigation events |

Store.__init__ in sentinel/store.py applies version 1 in a transaction and enables WAL mode. Store.connect opens a connection, enables foreign keys, scopes commit or rollback and closes the handle. Inserts use placeholders. The partial unique index on open incidents enforces one open incident per service. BEGIN IMMEDIATE serializes duplicate detection and insertion. Inventory updates only if enough stock remains and share a transaction with order creation.

Telemetry stores model features as JSON so the detector can evolve without adding a new column for each feature. Service/time and incident indexes support the current read paths. Production retention, connection pooling and Postgres migrations are open work.
