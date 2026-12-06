"""Read-only inspection of the local SentinelAI repository."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKED = ("sentinel/", "frontend/", "docs/")


def git(*arguments):
    try:
        command = ["git", "--no-pager", "-C", str(ROOT), "-c", "core.fsmonitor=false",
                   *arguments]
        result = subprocess.run(command, capture_output=True, timeout=3, check=False)
        return result.stdout.decode("utf-8", errors="replace") if result.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def recent(service=None):
    if not (ROOT / ".git").exists():
        return []
    entries = git("log", "-12", "--format=%H%x09%aI%x09%s", "--", *TRACKED)
    results = []
    for entry in entries.splitlines():
        commit, date, title = entry.split("\t", 2)
        files = git("show", "--no-ext-diff", "--no-textconv", "--format=", "--name-only",
                    commit, "--", *TRACKED).splitlines()
        if service is not None and not any(name.startswith("sentinel/") for name in files):
            continue
        results.append({"commit": commit, "date": date, "title": title, "files": files})
    return results


def diff(commit):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Expected a full local commit ID")
    if not any(item["commit"] == commit for item in recent()):
        raise LookupError("Commit is outside recent local history")
    output = git("show", "--no-ext-diff", "--no-textconv", "--format=", "--unified=3",
                 commit, "--", *TRACKED)
    return {"commit": commit, "diff": output[:24000], "truncated": len(output) > 24000}

