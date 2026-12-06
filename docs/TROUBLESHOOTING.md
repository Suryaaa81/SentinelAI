# Troubleshooting

- If python launches the Windows Store alias, install Python 3.12 or use the full path to an existing runtime to create the virtual environment.
- If a mutation returns 401, copy the current server's operator token into Settings. Reloading the tab clears its token.
- If simulation returns 403, restart with the --demo flag.
- If the evaluation page is empty, rerun evaluate with the same data directory the server uses.
- If the model fails integrity checks, run train while the server is down, then restart. Keep a backup before replacing a custom artifact.
- If SQLite reports an unavailable database, check the directory is writable and the database and WAL files stay together. Run /api/ready to confirm recovery.
- If localhost port 8080 is occupied, supply --port 8081 and open the corresponding URL.
- If Docker cannot connect to its engine, use the verified native setup until Docker Desktop is running.
