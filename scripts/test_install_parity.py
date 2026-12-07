"""Run: python3 scripts/test_install_parity.py (CI runs it in the install job).

Runs install.sh and install.ps1 with --dry-run over a matrix of inputs and
fails if their output differs, or if the model choice breaks the GPU and RAM
rule. Needs `sh` and `pwsh`.
"""

import itertools
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
PWSH = shutil.which("pwsh")
if not PWSH:
    # Skipping is only for a laptop without PowerShell; CI always has it.
    sys.exit("pwsh not found: install PowerShell 7" if os.environ.get("CI") else "skipped: pwsh not found")


def run(cmd: list[str], home: str, args: list[str]) -> str:
    env = {**os.environ, "HOME": home, "USERPROFILE": home}
    out = subprocess.run([*cmd, *args], capture_output=True, text=True, env=env, cwd=ROOT)
    return f"{out.returncode}\n{out.stdout}{out.stderr}".replace("\r\n", "\n")


def both(home: str, args: list[str]) -> str:
    args = [*args, "--dry-run"]
    sh = run(["sh", "install.sh"], home, args)
    ps = run([PWSH, "-NoProfile", "-File", "install.ps1"], home, args)
    assert sh == ps, f"{args}\n--- install.sh\n{sh}\n--- install.ps1\n{ps}"
    return sh


def chat(output: str) -> str:
    return next(line for line in output.splitlines() if line.startswith("Chat model: ")).split()[2]


BIG, SMALL = "ollama:llama3.1:8b", "ollama:qwen2.5:1.5b"
with tempfile.TemporaryDirectory() as home:
    for os_, gpu, ram, where in itertools.product(
        ["macos", "linux", "windows"], ["none", "nvidia", "apple"], ["8", "16", "32"], ["host", "bundled"]
    ):
        out = both(home, ["--os", os_, "--gpu", gpu, "--ram-gb", ram, "--ollama", where])
        usable = gpu == "nvidia" or (gpu == "apple" and where == "host")
        assert chat(out) == (BIG if usable and int(ram) >= 16 else SMALL), (os_, gpu, ram, where, out)
        assert "POSTGRES_PASSWORD=<generated>" in out
    out = both(home, ["--os", "linux", "--gpu", "none", "--ram-gb", "8", "--ollama", "bundled", "--model", BIG])
    assert chat(out) == BIG and "set by --model" in out
    for bad in (["--gpu", "amd"], ["--nope"], ["--ram-gb", "lots"]):
        assert both(home, bad).startswith("2\n"), bad
    # A re-run keeps the existing config, models and provider.
    conf = Path(home, ".plumbline")
    conf.mkdir()
    conf.joinpath(".env").write_text(
        f"PLUMBLINE_LLM={SMALL}\nPLUMBLINE_EMBEDDINGS=ollama:nomic-embed-text\n"
        "PLUMBLINE_MODEL_BASE_URL=http://ollama:11434\n",
        newline="\n",
    )
    out = both(home, ["--os", "linux", "--gpu", "nvidia", "--ram-gb", "32"])
    assert "keeping existing" in out and chat(out) == SMALL and "Ollama: bundled" in out, out
print("ok")
