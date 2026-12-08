"""Run: python3 scripts/test_check_commit_msg.py (CI runs it in the pre-commit job)."""

import re
from pathlib import Path

from check_commit_msg import message_error, subject_error

OK = [
    "feat(api): add search (#12)",
    "chore: trailing whitespace and final newlines (#138)",
    "fix(frontend)!: drop the old prop (#7)",
    "refactor: One timestamp format across the API (#130) (#133)",  # squash title
    "feat: x (#1)\n\nBody text.\n# a comment git adds",
    "Merge branch 'main' into feat/x",
    'Revert "feat: x (#1)"',
    "fixup! feat: x (#1)",
]
BAD = [
    "added search",  # no type
    "feat(api): add search",  # no #N
    "feat(): add search (#1)",  # empty area
    "wip: add search (#1)",  # type not allowed
    "feat:add search (#1)",  # no space after colon
    "",
]

for m in OK:
    assert message_error(m) is None, m
for m in BAD:
    assert message_error(m), m
assert subject_error("fix(api): reject empty queries (#42)") is None
# PR titles use the same rule, with GitHub's PR number possibly appended.
assert subject_error("chore(tooling): pre-commit hooks (#138) (#141)") is None
assert subject_error("chore(tooling): pre-commit hooks") is not None
# The rag-triage planning-commit template must pass the hook: read it from the skill.
skill = Path(__file__).parent.parent / ".claude/skills/rag-triage/SKILL.md"
template = re.search(
    r"`(docs\(openspec\): plan <title> \(#<N>\))`", skill.read_text(encoding="utf-8")
)
assert template, "rag-triage planning-commit template changed: update this test"
for title in (
    "PDF connector keeps table rows together",
    "Tighten closed response sets from `str` to `Literal`",
    "chore(skills): rag-triage subject: fails the hook",
):
    subject = template[1].replace("<title>", title).replace("<N>", "80")
    assert subject_error(subject) is None, subject
print("ok")
