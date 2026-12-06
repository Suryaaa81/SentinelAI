# SentinelAI contributor guide

Keep the single-process development path working with Python 3.12 and its standard library. Put telemetry rules in sentinel/engine.py, detector code in sentinel/model.py, persistence in sentinel/store.py, and DOM rendering in frontend/app.js. Keep synthetic provenance explicit. Use bound SQLite parameters, textContent for untrusted strings and authorized API mutations.

Run python -m unittest discover -s tests -v, python -m compileall -q sentinel tests, node --check frontend/app.js and python -m sentinel evaluate. For browser testing, install Playwright and start a fresh --demo instance with a known test token and an evaluation artifact. Set SENTINEL_TOKEN for the browser test process and run node frontend/tests/smoke.cjs. SENTINEL_BROWSER and SENTINEL_PLAYWRIGHT optionally point to a browser binary and a module directory. Keep data and runtime artifacts outside Git.

Consult DEVELOPMENT_STATUS.md before expanding architecture or benchmarks.
