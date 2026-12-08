"""Starter questions: which passages to send the model, which of its questions to trust, and the per-document check."""

import logging
import re
from collections import Counter
from collections.abc import Callable

import httpx
import psycopg

from plumbline.core.retrieval import Scope
from plumbline.features.collections import service as collections_service
from plumbline.features.starter_questions import repo

MAX_QUESTIONS = 3  # written per document
SERVED = 3  # returned per request, from different documents
MAX_LENGTH = 300  # matches the CHECK on starter_questions.question
MAX_FAILED_ATTEMPTS = 3  # then the document counts as processed; matches the CHECKs on starter_question_runs
# The model or embeddings server cannot be reached, so every document would fail the
# same way: the job stops and no document burns an attempt. Observed with the real
# stack: the chat model raises httpx.ConnectError (not a builtin ConnectionError); the
# embeddings client raises a builtin ConnectionError caused by httpx.ConnectError.
# A ReadTimeout is not here: the server answered too slowly for this one document, so it
# counts against that document (else a document too slow for the machine would stop
# every job). The other httpx errors (ReadError, WriteError, RemoteProtocolError,
# WriteTimeout, PoolTimeout) count against the document too.
UNREACHABLE = (ConnectionError, httpx.ConnectError, httpx.ConnectTimeout)

log = logging.getLogger(__name__)

PROMPT = """You write starter questions for a document search tool. Below are numbered passages from one document. Write up to 3 questions a new user could ask about it.

- Put one question on each line.
- Each line ends with the number of the passage that answers it, in square brackets, for example [2].
- Use the document's own terms.
- Each question must be answerable from that one passage alone.
- Do not copy a sentence from a passage word for word.
- Write only the question lines, nothing else.

Passages:

{passages}"""

# A line is `[k] question` or `question [k]`, optionally behind a bullet or `1.` / `1)` numbering.
_BULLET = re.compile(r"^\s*(?:[-*•]\s+|\d+[.)]\s+)?")
_TAG = re.compile(r"\[\d+\]")
_LEADING = re.compile(r"^\[(\d+)\]\s*(.*?)\s*$")
_TRAILING = re.compile(r"^(.*?)\s*\[(\d+)\]\s*$")


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def pick_passages(n: int) -> list[int]:
    """Positions (in ordinal order) of the chunks to send: the first, then three evenly spaced."""
    return sorted({0, *(i * n // 4 for i in (1, 2, 3))}) if n else []


def parse_questions(
    reply: str, passages: list[str], drops: Counter | None = None
) -> list[tuple[int, str]]:
    """`(index into passages, question)` pairs, at most MAX_QUESTIONS, in reply order.

    The tag `[k]` counts passages from 1, as the prompt numbers them. It may sit at
    the start of the line (`[1] question`, as small models write it) or at the end
    (`question [1]`). The model's output is untrusted, so a line is dropped when it
    has no tag, more than one tag, a tag in the middle, a tag outside
    1..len(passages), no question, more than MAX_LENGTH characters, a question
    that appears inside a passage (compared lower-cased, whitespace collapsed),
    or a question that repeats an earlier one in the reply (compared the same way).

    When `drops` is given, each dropped non-blank line adds 1 to the key of the first
    rule that drops it, checked in this order: `no_tag` (not exactly one tag, or not
    at either end), `out_of_range`, `empty`, `too_long`, `copied`, `duplicate`.
    Blank lines, and lines after the MAX_QUESTIONS-th kept one, count nothing.
    """
    texts = [_norm(p) for p in passages]
    seen: set[str] = set()
    kept: list[tuple[int, str]] = []

    def drop(reason: str) -> None:
        if drops is not None:
            drops[reason] += 1

    for line in reply.splitlines():
        if not line.strip():
            continue
        text = _BULLET.sub("", line, count=1)
        if len(_TAG.findall(text)) != 1:
            drop("no_tag")
            continue
        if match := _LEADING.match(text):
            tag, question = int(match.group(1)), match.group(2)
        elif match := _TRAILING.match(text):
            question, tag = match.group(1), int(match.group(2))
        else:
            drop("no_tag")
            continue
        key = _norm(question)
        if not 1 <= tag <= len(passages):
            drop("out_of_range")
        elif not question:
            drop("empty")
        elif len(question) > MAX_LENGTH:
            drop("too_long")
        elif any(key in t for t in texts):
            drop("copied")
        elif key in seen:
            drop("duplicate")
        else:
            seen.add(key)
            kept.append((tag - 1, question))
            if len(kept) == MAX_QUESTIONS:
                break
    return kept


def process_document(
    conn: psycopg.Connection,
    document_pk: int,
    llm,
    retriever,
    threshold: float,
    top_k: int,
) -> tuple[int, int]:
    """Write and check starter questions for one document; `(generated, kept)`.

    Passages, model call, parsing and retrieval checks run first, outside any
    transaction: the model can take minutes. Then one short transaction stores the
    kept questions and the run row (`failed_attempts` of an earlier failure is kept).
    `top_k` is answering's own, given by the caller. Any error before that propagates
    and stores nothing; recording the failure is `sweep`'s job. `generated` counts the questions that
    survived parsing; a question is kept when `retriever.retrieve(question, Scope(),
    top_k)` has a top score at or above `threshold` and returns the chunk it was
    written from. If the document was deleted meanwhile, nothing is stored and `kept`
    is 0.
    """
    chunks = repo.chunks_at(
        conn, document_pk, pick_passages(repo.chunk_count(conn, document_pk))
    )
    pairs: list[tuple[int, str]] = []
    if chunks:
        sources = "\n\n".join(f"[{i}] {c.text}" for i, c in enumerate(chunks, 1))
        reply = llm.invoke(PROMPT.format(passages=sources)).content
        drops: Counter = Counter()
        pairs = parse_questions(reply, [c.text for c in chunks], drops)
        if not pairs:  # numbers only: replies quote the user's documents
            lines = sum(1 for line in reply.splitlines() if line.strip())
            log.warning(
                "starter questions: document %s parsed to 0 questions:"
                " reply_chars=%d lines=%d no_tag=%d out_of_range=%d empty=%d"
                " too_long=%d copied=%d duplicate=%d",
                document_pk,
                len(reply),
                lines,
                drops["no_tag"],
                drops["out_of_range"],
                drops["empty"],
                drops["too_long"],
                drops["copied"],
                drops["duplicate"],
            )
    kept = []
    for index, question in pairs:
        found = retriever.retrieve(question, Scope(), top_k)
        source = chunks[index].id
        if (
            found
            and found[0].score >= threshold
            and any(c.chunk_id == source for c in found)
        ):
            kept.append((source, question))
    with conn.transaction():
        if not repo.lock_document(conn, document_pk):
            return len(pairs), 0
        for source, question in kept:
            repo.insert_question(conn, document_pk, source, question)
        repo.mark_processed(conn, document_pk, len(pairs), len(kept))
    return len(pairs), len(kept)


def _record_failure(conn: psycopg.Connection, document_pk: int) -> None:
    """Count the failed attempt in one short transaction; nothing if the document is gone."""
    with conn.transaction():
        if repo.lock_document(conn, document_pk):
            repo.record_failure(conn, document_pk, MAX_FAILED_ATTEMPTS)


def sweep(
    conn: psycopg.Connection,
    llm,
    retriever,
    threshold: float,
    top_k: int,
    progress: Callable[[int, int], None],
) -> dict:
    """The job: process unprocessed documents, newest first, re-querying after each
    so a document uploaded meanwhile is picked up, until none remain. Returns
    `{"documents", "generated", "kept"}`; `documents` counts documents attempted,
    a failed one included (it adds 0 to `generated` and `kept`).

    Each document is attempted at most once per sweep. One failing document does not
    fail the job: the failure is logged (with its stack trace) and counted in the
    document's `failed_attempts`, and the sweep moves on; after MAX_FAILED_ATTEMPTS
    the document counts as processed and is skipped. An UNREACHABLE model fails the
    whole job instead and counts against no document.
    `progress(done, total)` reports documents done of documents seen so far."""
    done = generated = kept = 0
    attempted: list[int] = []
    while True:
        pending = repo.next_unprocessed(conn, attempted)
        progress(done, done + (pending.remaining if pending else 0))
        if pending is None:
            return {"documents": done, "generated": generated, "kept": kept}
        attempted.append(pending.pk)
        try:
            g, k = process_document(conn, pending.pk, llm, retriever, threshold, top_k)
        except UNREACHABLE:
            raise
        except Exception:
            log.exception("starter questions failed for document %s", pending.pk)
            _record_failure(conn, pending.pk)
            g = k = 0
        done, generated, kept = done + 1, generated + g, kept + k


def has_unprocessed(conn: psycopg.Connection) -> bool:
    """Whether any document still needs the sweep (the startup check)."""
    return repo.next_unprocessed(conn) is not None


def list_questions(conn: psycopg.Connection, scope: list[str] | None) -> dict:
    """`{"questions": [...]}`: at most SERVED, from different documents, newest
    documents first, one random question each. `scope` is `col_` public ids (none or
    empty means all documents); unknown ids are dropped, so only unknown ones give an
    empty list. Public ids only."""
    resolved = collections_service.resolve_scope(conn, scope)
    ids = None if resolved is None else resolved["pks"]
    return {
        "questions": [
            {
                "question": r.question,
                "document_id": r.document_public_id,
                "document_title": r.document_title,
            }
            for r in repo.pick(conn, SERVED, ids)
        ]
    }
