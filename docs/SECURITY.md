# Security and threat model

SentinelAI is a single-operator local lab. Its primary assets are telemetry, the local database and the operator token. Entry points include API requests, the browser, model artifacts and local Git history. Loopback is the default trust boundary.

- A bearer token protects state changes. It stays in browser memory for the active tab.
- SQLite queries bind inputs. Static files use a fixed URL map. Repository reads use a fixed checkout root, bounded commands, a restricted path set and commit IDs from recent history.
- Telemetry origin is assigned at ingestion. Log text and retrieved content are rendered with textContent. Keep actual credentials out of telemetry, the Git history and config files.
- Input bodies and request timeouts are bounded. The server uses a same-origin browser policy and a fixed content security policy.
- Demo scenarios generate bounded synthetic metrics. No scenario directs traffic outside the local application or consumes host resources intentionally.

GET data is readable by clients that can reach the service. There is no TLS, multi-user role model, tenant separation or production request-rate limit. Exposed deployments would need an authenticated TLS proxy and a production application server. The isolated verifier requires an authorized operator and a local sentinelai-local Docker image built from this checkout. Its fixed command uses CPU, memory and process limits, a read-only filesystem, no host mounts and no network. The result records fixture validation status. The proposed diff is never applied by the service.
