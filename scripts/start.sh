#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
if [[ ! -x .venv/bin/python ]]; then
  "${SENTINEL_PYTHON:-python3.12}" -m venv --without-pip .venv
fi
exec .venv/bin/python -m sentinel serve --demo --port "${1:-8080}"
