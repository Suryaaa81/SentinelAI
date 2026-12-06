# Deployment

Follow the README to run with a Python 3.12 virtual environment. Stop an interactive run with Ctrl+C. For a fresh isolated run set a new data directory with --data PATH before the serve subcommand. The original directory remains available for debugging or rollback.

For Compose, create an untracked .env with a unique SENTINEL_TOKEN. Then run docker compose up --build. The binding publishes port 8080 on loopback and the named volume preserves database state. Run docker compose exec sentinel python -m sentinel evaluate to create the benchmark inside that volume. Use docker compose down to stop it. Compose syntax was checked locally. Its daemon was unavailable for image build and runtime validation.

Public hosting is future work. For a private demo on another workstation, use the local run path and screen share. The static frontend ships directly with the backend and requires no bundler.

For the native patch workflow, build the image with docker compose build, then run the Python server on the host with --demo. Use the config scenario and approve its fixture validation. The host process talks to Docker and passes only the proposed fixture JSON on stdin. The normal Compose service deliberately has no Docker socket.

For optional local reranking, start Ollama separately and set SENTINEL_OLLAMA_MODEL to a locally installed model name before starting SentinelAI. The standard investigation path works without that setting.

## Hosted demonstration

The Docker image honors PORT. Set SENTINEL_HOSTED=1 and a random SENTINEL_TOKEN of at least 24 characters. Publish it through the host's HTTPS endpoint. The browser prompts for username operator and the token as the password. Readiness and health remain unauthenticated for platform probes. Hosted evaluation uses the recorded benchmark if no new evaluation has been run.

The Render Blueprint selects the free Docker web service and generates a token. Retrieve it from the service's Environment page. SQLite data on Render Free resets on restart or redeploy. Use this configuration for a demo rather than operational incident records.
