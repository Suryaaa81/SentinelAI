# API reference

Responses are JSON under /api. POST operations require Authorization with a Bearer operator token and application/json. Payloads are bounded to 16 KiB. Errors return an error field. The service returns 400 for validation errors, 401 for missing authorization, 403 for a disabled simulation, 404 for a missing record or route, and 503 for SQLite errors.

| Route | Method | Input or result |
| --- | --- | --- |
| /api/health, /api/ready | GET | Process availability and database readiness |
| /api/overview | GET | Counts and latest signals per monitored service |
| /api/products | GET | Catalog and available inventory |
| /api/orders | POST | sku and quantity, simulated checkout |
| /api/telemetry | GET | service, severity, request, incident, since, until, offset and limit |
| /api/telemetry | POST | service, metrics, message and optional trace_id |
| /api/anomalies | GET | Telemetry filter limited to anomalous rows |
| /api/incidents | GET | status, service, limit and offset |
| /api/incidents/{id} | GET | Findings, current status and timeline |
| /api/incidents/{id}/investigate | POST | Empty object |
| /api/incidents/{id}/review | POST | action of resolve or reopen |
| /api/incidents/{id}/validate-patch | POST | approved true for the current draft fixture diff |
| /api/search | GET | q for playbook search |
| /api/model | GET | Model metadata and thresholds |
| /api/evaluation | GET | Saved benchmark summary, or null |
| /api/settings | GET | Enabled capabilities and scenario IDs |
| /api/simulate | POST | count from 1 to 40, optional scenario and integer seed |
| /api/reset | POST | Empty object |
| /api/repository | GET | Recent tracked local commits and file lists |
| /api/repository/diff | GET | commit, a full SHA from the recent list |

Timestamp filters compare UTC ISO strings as stored. The telemetry metrics object accepts numeric fields latency_ms, error_rate as a fraction, cpu and memory as percentages, and connections. Missing values use training medians for model scoring. Supply at least one measured value.

Example with curl from Bash.

```bash
curl -s http://127.0.0.1:8080/api/ready
curl -s http://127.0.0.1:8080/api/simulate \
  -H "Authorization: Bearer $SENTINEL_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"scenario":"db-pool","count":2}'
```
