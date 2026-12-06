# Modify SentinelAI

Use a Git branch for your work. To undo a trial that you want to discard, revert the changes you made in that branch. Back up SQLite data before changing schema. Run the affected tests after both the change and its reversal.

| Change | Where and how | Verify and watch for |
| --- | --- | --- |
| Rename the application | Edit the title and brand in frontend/index.html and project heading in README.md. Keep the Python module stable unless you want to update all commands. | Reload and run the CLI. Watch for mismatched page titles and package names. |
| Set colors and typography | Edit the variables and body font at the top of frontend/style.css. | Check contrast, keyboard focus and mobile width. |
| Add a page | Add an anchor in index.html, a title and page function in app.js, and register it in pages. | Open the hash directly and check loading, error and empty states. |
| Add an API | Add a branch in Handler.get or post before the route fallback. Use bound parameters for any database query. | Add an HttpTests case and check authorization for writes. |
| Add a database field | Add the field via the next migration in store.py. Update the insert and response paths that use the table. | Test fresh and previous databases with an explicit default or backfill. |
| Add a migration | Increment user_version only after schema actions complete in a transaction. Route every supported existing version. | Test interrupted updates against a copied database. Revert the schema via a reverse migration or restore the backup. |
| Add a service | Extend demo.SERVICES with its dependency list. Supply telemetry and add cases to the workload tests. | Compare generated event counts and ensure dependencies exist. |
| Add a fault | Extend SCENARIOS with service, message, cause and bounded overrides. Add an ACTIONS entry and keep the two names aligned. | Run test_all_scenarios. Confirm that every fault is scoped to one finite batch. |
| Add a model feature | Extend FEATURES and its scale floor in model.py, generate training values, validate units and bump VERSION. | Retrain, test missing fields and check that old artifact versions fail clearly. |
| Retrain | Stop the server and run python -m sentinel train. Restart and inspect /api/model. | Test against the held-out suite. Restore a previously saved compatible artifact if needed. |
| Adjust thresholds | Change the trained threshold defaults in model.train, then rebuild the artifact. | Compare confusion matrices using an independent test set. Check which rule opened the incident. |
| Change the LLM | Set SENTINEL_OLLAMA_MODEL to a model already available to a local Ollama instance. For another local provider implement an equivalent response boundary in provider.py. | Mock timeout and malformed responses. Preserve evidence fallback. |
| Adjust investigation instructions | Edit the system message in provider.rerank or the service, score and candidate limits in Engine.investigate. | Confirm out-of-corpus IDs and duplicate IDs fail validation. |
| Add an investigation tool | Add a bounded read-only operation in engine.py and record what evidence it returns with source references. | Check behavior when that tool cannot return evidence. Keep investigation short on failure. |
| Index more content | Add a sanitized playbook entry to playbooks.py. For a larger corpus, add an allowlist, stable source positions and content hashes before building an index. | Query for a synonym and confirm the citation resolves. Check that credentials never enter the corpus. |
| Change retrieval | Adjust cosine and overlap weights in playbooks.search, preserving stable tie-breaking. | Compare Recall@5 and MRR on paraphrased held-out queries. |
| Add a test | Add a method to the relevant unittest class in tests/test_sentinel.py. Use a temporary data directory. | Run python -m unittest discover -s tests -v. Check that test order does not change the result. |
| Debug an API call | Inspect the browser network request and the dispatch path in server.py. Reproduce the request with curl. | Confirm correct content type, Bearer header on mutations, and status code. Avoid printing tokens. |
| Debug SQLite | Check SENTINEL_DATA, /api/ready and migration version. Test with a copy of the database. | Confirm startup against the copy. Restore the path or backup if needed. |
| Ship an update | Run tests and the benchmark, back up data, then restart the local process from the updated checkout. Rebuild Compose only after checking its runtime on your machine. | Check readiness, run a new simulation and review the logs. Roll back to the previous commit with its compatible data copy. |

## Unsolved assignments

1. Add a trace drill-down view that lists all service observations sharing a trace ID.
2. Add test cases for borderline anomalies near the normal range and report how each detector responds.
3. Evaluate retrieval on ten paraphrases that omit exact words from scenario messages.
4. Add a safe telemetry retention policy with an explicit cutoff and an audit record.
5. Add a way to recover an investigation interrupted by process shutdown. Test that a second worker cannot claim it twice.
