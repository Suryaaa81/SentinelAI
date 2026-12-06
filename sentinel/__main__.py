"""Run the application, train an artifact, or execute the benchmark."""
import argparse
import json
import os
import random
import sys
from pathlib import Path

from .demo import normal
from .evaluation import evaluate
from .model import save, train


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path(os.getenv("SENTINEL_DATA", "data")))
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve")
    serve.add_argument("--port", type=int, default=os.getenv("PORT", "8080"))
    serve.add_argument("--demo", action="store_true")
    serve.add_argument("--host", default="127.0.0.1", choices=("127.0.0.1", "0.0.0.0"))
    commands.add_parser("train")
    commands.add_parser("evaluate")
    commands.add_parser("verify-profile")
    options = parser.parse_args()
    if options.command == "verify-profile":
        from .verification import validate_profile
        try:
            validate_profile(json.loads(sys.stdin.read(4096)))
        except ValueError as error:
            print(f"Payment profile check failed: {error}")
            raise SystemExit(1) from error
        print("Payment profile check passed")
        return
    options.data.mkdir(parents=True, exist_ok=True)
    if options.command == "serve":
        from .server import run
        run(options)
    elif options.command == "train":
        rng = random.Random(101)
        save(options.data / "model.json", train([normal(rng) for _ in range(512)]))
        print(options.data / "model.json")
    else:
        result = evaluate()
        path = options.data / "evaluation.json"
        path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps({key: value for key, value in result.items() if not key.startswith("raw_")}, indent=2))


if __name__ == "__main__":
    main()
