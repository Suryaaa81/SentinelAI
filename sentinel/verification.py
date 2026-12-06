"""Review a single allowlisted correction to a demonstration fixture."""
import difflib
import json
import subprocess
from pathlib import Path
from uuid import uuid4

PROFILE = Path(__file__).with_name("payment_profile.json")
IMAGE = "sentinelai-local"


def validate_profile(profile):
    if not isinstance(profile, dict) or profile.get("mode") != "simulated":
        raise ValueError("Payment profile must use simulated mode")
    return profile


def proposal():
    original = PROFILE.read_text(encoding="utf-8-sig")
    profile = json.loads(original)
    updated = json.dumps({**profile, "mode": "simulated"}, indent=2) + "\n"
    delta = "".join(difflib.unified_diff(original.splitlines(keepends=True),
                                        updated.splitlines(keepends=True),
                                        "a/sentinel/payment_profile.json",
                                        "b/sentinel/payment_profile.json"))
    return {"diff": delta, "profile": updated,
            "explanation": "Restore the demo fixture to the only supported simulated payment mode.",
            "side_effects": "Applying the diff removes the invalid-configuration simulation signal."}


def docker_ready():
    try:
        result = subprocess.run(["docker", "image", "inspect", IMAGE], timeout=3,
                                capture_output=True, check=False)
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def verify(profile):
    if not docker_ready():
        return {"status": "Unavailable", "output": "The local verifier image or Docker daemon is unavailable."}
    name = "sentinel-verify-" + uuid4().hex
    command = ["docker", "run", "--rm", "--pull=never", "--name", name, "--network=none",
               "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
               "--memory=128m", "--cpus=.5", "--pids-limit=32", "--user=65532:65532",
               "--entrypoint=python", "-i", IMAGE, "-m", "sentinel", "verify-profile"]
    try:
        result = subprocess.run(command, input=profile, capture_output=True, text=True,
                                timeout=12, check=False)
        return {"status": "Passed" if result.returncode == 0 else "Failed",
                "output": (result.stdout + result.stderr)[-3000:]}
    except subprocess.TimeoutExpired:
        try:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=3, check=False)
        except (OSError, subprocess.TimeoutExpired):
            pass
        return {"status": "Failed", "output": "Verification timed out."}
    except OSError:
        return {"status": "Failed", "output": "Docker could not start the verifier."}
