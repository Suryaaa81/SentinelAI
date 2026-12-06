# Portfolio material

**SentinelAI · Local reliability and incident investigation lab**

Python 3.12, SQLite, JavaScript, Playwright, Docker Compose, GitHub Actions.

Built a local reliability lab that scores telemetry, tracks incident evidence and connects operator decisions to an audit trail.

- Implemented a dependency-free Isolation Forest and robust statistical detector with persisted model metadata and a reproducible 280-observation synthetic benchmark.
- Integrated transactional SQLite incident deduplication, request and trace identifiers, and source-cited playbook retrieval across ten controlled scenarios.
- Built and browser-tested a responsive console covering synthetic workload generation, incident investigation, operator review and reset.

**ATS description**

SentinelAI combines Python backend development, a REST-style JSON API, SQLite transactions, classical machine learning and retrieval. Its benchmark compares static limits, robust deviation and Isolation Forest. The static and robust models reached 1.000 F1 on deliberately separated synthetic cases, while Isolation Forest reached 0.145 F1 at its configured threshold. Results are included alongside limitations.

| Role | Emphasis |
| --- | --- |
| AI/ML Engineer | Detector implementation, feature isolation and confusion matrices |
| Applied AI Engineer | Evidence-grounded retrieval, constrained local model integration and fallback |
| Python Developer | Standard-library implementation, CLI and deterministic fixtures |
| Backend Developer | REST routes, SQL transactions, idempotent incident claiming |
| Software Engineer | Tests, reproducible setup and documented trade-offs |
| Full-Stack Developer | Browser workflows, responsive console and same-origin API |

**GitHub description**

Local AIOps lab with synthetic incidents, anomaly detection, source-cited retrieval and a responsive operator console.

**LinkedIn draft**

I built SentinelAI to learn how reliability signals become actionable incidents. The local demo starts with synthetic commerce telemetry and takes it through anomaly detection, investigation and operator review. In my controlled benchmark, basic thresholds beat Isolation Forest. That was a useful result to investigate, and the repository includes the raw data so others can reproduce it.

**Case study and video outline**

Start with the challenge of turning noisy observations into a useful incident record. Show the bounded workload and a normal overview, then run db-pool and follow the evidence into its incident. Explain SQLite deduplication and the resolver state change. End with the benchmark comparison and explain the limitations of generated data and shared retrieval vocabulary.

Use first-person drafts only after reviewing the implementation and confirming which work you can accurately describe as your own.
