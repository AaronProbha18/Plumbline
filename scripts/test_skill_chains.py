"""Run: python3 scripts/test_skill_chains.py (CI runs it in the pre-commit job).

Publishing steps in the loop skills must stop at the first failure (#195).
"""

import re
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / ".claude" / "skills"
PUBLISH = r"(git push|gh pr (create|edit)|gh issue (edit|comment)|board\.sh)"
PIPED = re.compile(PUBLISH + r"[^\n]*\|\s*(tail|head|grep)\b")

for name in ("rag-pr", "rag-triage", "rag-quick"):
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    assert not PIPED.search(text), f"{name}: publishing command piped into a filter"
    if name == "rag-pr":
        assert "bash -c 'set -euo pipefail" in text, "rag-pr: pattern missing"
    else:
        flat = " ".join(text.split())
        assert '`rag-pr`\'s "Publishing chains"' in flat, (
            f"{name}: no pointer to rag-pr"
        )

# The check itself catches a piped push.
assert PIPED.search("git push -q -u origin x 2>&1 | tail -1")
print("ok")
