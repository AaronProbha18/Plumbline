"""Which passages to send the model, and which of its questions to trust."""

import re

MAX_QUESTIONS = 3
MAX_LENGTH = 300  # matches the CHECK on starter_questions.question

# A line is `question [k]`, optionally behind a bullet or `1.` / `1)` numbering.
_LINE = re.compile(r"^\s*(?:[-*•]\s+|\d+[.)]\s+)?(.*?)\s*\[(\d+)\]\s*$")


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def pick_passages(n: int) -> list[int]:
    """Positions (in ordinal order) of the chunks to send: the first, then three evenly spaced."""
    return sorted({0, *(i * n // 4 for i in (1, 2, 3))}) if n else []


def parse_questions(reply: str, passages: list[str]) -> list[tuple[int, str]]:
    """`(index into passages, question)` pairs, at most MAX_QUESTIONS, in reply order.

    The tag `[k]` counts passages from 1, as the prompt numbers them. The model's
    output is untrusted, so a line is dropped when it has no tag, a tag outside
    1..len(passages), no question, more than MAX_LENGTH characters, a question
    that appears inside a passage (compared lower-cased, whitespace collapsed),
    or a question that repeats an earlier one in the reply (compared the same way).
    """
    texts = [_norm(p) for p in passages]
    seen: set[str] = set()
    kept: list[tuple[int, str]] = []
    for line in reply.splitlines():
        match = _LINE.match(line)
        if not match:
            continue
        question, tag = match.group(1).strip(), int(match.group(2))
        key = _norm(question)
        if (
            not 1 <= tag <= len(passages)
            or not question
            or len(question) > MAX_LENGTH
            or any(key in t for t in texts)
            or key in seen
        ):
            continue
        seen.add(key)
        kept.append((tag - 1, question))
        if len(kept) == MAX_QUESTIONS:
            break
    return kept
