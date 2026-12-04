"""commit-msg hook: the subject must read `type[(area)]: summary (#N)`.

Used by .pre-commit-config.yaml (argv[1] is the message file). The squash-merge
title check in CI reuses `subject_error`.
"""

import re
import sys

TYPES = "feat|fix|chore|refactor|docs|ci|test|perf|build|revert"
# GitHub appends the PR number to a squash title: `... (#138) (#141)`.
SUBJECT = re.compile(rf"^({TYPES})(\([^)\s][^)]*\))?!?: \S.* \(#\d+\)( \(#\d+\))?$")
GENERATED = ("Merge ", 'Revert "', "fixup! ", "squash! ", "amend! ")
TRAILER = re.compile(r"^co-authored-by:", re.IGNORECASE)
HELP = (
    "Expected: type[(area)]: summary (#N)\n"
    f"  type is one of: {', '.join(TYPES.split('|'))}\n"
    "  e.g. fix(api): reject empty queries (#42)\n"
    "  No Co-Authored-By trailer."
)


def subject_error(subject: str) -> str | None:
    if subject.startswith(GENERATED) or SUBJECT.match(subject):
        return None
    return f"bad subject: {subject!r}"


def message_error(message: str) -> str | None:
    lines = [ln for ln in message.splitlines() if not ln.startswith("#")]
    subject = next((ln for ln in lines if ln.strip()), "")
    if any(TRAILER.match(ln) for ln in lines):
        return "Co-Authored-By trailers are not allowed"
    return subject_error(subject)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        error = message_error(f.read())
    if error:
        sys.exit(f"commit-msg: {error}\n{HELP}")
