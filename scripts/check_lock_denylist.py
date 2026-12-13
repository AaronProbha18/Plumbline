"""Fail if the full `litellm` package, or a compromised `litellm-core` release, is in a uv.lock.

Default lock: backend/uv.lock. The project depends on `litellm-core` only.
"""

import sys
import tomllib
from pathlib import Path

BAD_CORE = {"1.82.7", "1.82.8", "1.107.0"}

lock = Path(sys.argv[1] if len(sys.argv) > 1 else "backend/uv.lock")
packages = tomllib.loads(lock.read_text(encoding="utf-8"))["package"]
hits = [
    f"{p['name']} {p['version']}"
    for p in packages
    if p["name"] == "litellm"
    or (p["name"] == "litellm-core" and p["version"] in BAD_CORE)
]
if hits:
    sys.exit(f"forbidden in {lock}: {', '.join(hits)}")
