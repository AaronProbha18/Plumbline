"""Fail if a compromised litellm release resolves in a uv.lock (default: backend/uv.lock)."""

import sys
import tomllib
from pathlib import Path

BAD = {
    "litellm": {"1.82.7", "1.82.8", "1.107.0"},
    "litellm-core": {"1.82.7", "1.82.8", "1.107.0"},
}

lock = Path(sys.argv[1] if len(sys.argv) > 1 else "backend/uv.lock")
packages = tomllib.loads(lock.read_text(encoding="utf-8"))["package"]
hits = [
    f"{p['name']} {p['version']}"
    for p in packages
    if p["version"] in BAD.get(p["name"], ())
]
if hits:
    sys.exit(f"compromised release in {lock}: {', '.join(hits)}")
