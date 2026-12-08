"""Questions the documents could not answer: listing, dismissing and the re-check."""

import logging
from collections.abc import Callable

import psycopg

from plumbline.answering.graph import build_graph
from plumbline.core.errors import InvalidInput, NotFound, Unavailable
from plumbline.core.protocols import JobRunner
from plumbline.core.retrieval import Scope
from plumbline.features.unanswered import repo
from plumbline.features.unanswered.schemas import DismissRequest

log = logging.getLogger(__name__)

LIMIT = 100


class InvalidDays(InvalidInput):
    """`days` is not 7, 30, 90 or absent."""


class ReasonRequired(InvalidInput):
    """A Marked wrong group needs a dismissal reason."""


def ensure_row(conn: psycopg.Connection, answer_public_id: str) -> None:
    """Make sure the answer's question has an `unanswered_questions` row. Opens no
    transaction: the caller runs it inside its own."""
    repo.ensure_row(conn, answer_public_id)


def _item(g: repo.Group) -> dict:
    return {
        "id": g.public_id,
        "question": g.question,
        "count": g.count,
        "last_asked_at": g.last_asked_at,
        "reason": g.reason,
        "feedback_reason": g.feedback_reason,
        "dismissal_reason": g.dismissal_reason,
        "dismissed_at": g.dismissed_at,
        "count_since_dismissed": g.count_since_dismissed,
        "may_be_answered": g.may_be_answered,
    }


def list_groups(
    conn: psycopg.Connection, days: int | None, dismissed: bool = False
) -> dict:
    """`{"items", "counts"}`: groups newest last_asked_at first, and the open and
    dismissed group counts for the range. `days` None means all time.

    Items are only the dismissed groups when `dismissed`, otherwise only the others,
    at most `LIMIT` of them; `counts` are the full totals. Raises InvalidDays.
    """
    if days not in (None, 7, 30, 90):
        raise InvalidDays("days must be 7, 30 or 90")
    # ponytail: the query still reads every group in the range; move to SQL LIMIT
    # plus a separate count query if that gets slow
    rows = repo.list_rows(conn, days)
    shown = [g for g in rows if (g.dismissed_at is not None) == dismissed]
    n_dismissed = sum(g.dismissed_at is not None for g in rows)
    return {
        "items": [_item(g) for g in shown[:LIMIT]],
        "counts": {"open": len(rows) - n_dismissed, "dismissed": n_dismissed},
    }


def dismiss(conn: psycopg.Connection, public_id: str, req: DismissRequest) -> None:
    """Hide the group. Raises NotFound, or ReasonRequired for Marked wrong."""
    key = repo.find_key(conn, public_id)
    if key is None:
        raise NotFound("Not found")
    if not repo.latest_is_refusal(conn, key) and req.reason is None:
        raise ReasonRequired("a reason is required for a Marked wrong question")
    repo.mark_dismissed(conn, public_id, req.reason, req.note)


def restore(conn: psycopg.Connection, public_id: str) -> None:
    """Show the group again. Raises NotFound."""
    if not repo.mark_restored(conn, public_id):
        raise NotFound("Not found")


def recheck(
    conn: psycopg.Connection, public_id: str, retriever, llm, threshold: float
) -> dict:
    """Ask the group's latest question through the chat pipeline, recording nothing
    but the outcome on the group. Raises NotFound if the id is unknown or dismissed.

    A cited answer resolves the group with its first citation's document; a refusal
    only stamps `last_rechecked_at`. Any failure while looking up, asking or recording
    raises Unavailable.
    """
    try:
        key = repo.find_open_key(conn, public_id)
        question = None if key is None else repo.latest_question(conn, key)
        if question is None:
            outcome = None
        else:
            result = build_graph(retriever, llm, threshold).invoke(
                {"question": question, "scope": Scope()}
            )
            if result["abstained"] or not result["citations"]:
                repo.mark_rechecked(conn, public_id)
                outcome = {"resolved": False}
            else:
                first = result["citations"][0]
                repo.mark_resolved(
                    conn, public_id, first["document_id"], first["title"]
                )
                outcome = {"resolved": True, "document_title": first["title"]}
    except Exception as exc:
        log.exception("re-check failed")
        raise Unavailable("Re-check failed") from exc
    if outcome is None:
        raise NotFound("Not found")
    return outcome


def start_recheck_all(
    conn: psycopg.Connection, runner: JobRunner, days: int | None
) -> tuple[str, bool]:
    """Submit a Re-check all job for the open groups the list shows now (same range,
    at most `LIMIT`). Returns `(job_id, created)`; `created` is False when one is
    already running. Raises InvalidDays."""
    ids = [g["id"] for g in list_groups(conn, days)["items"]]
    return runner.submit("recheck_all", {"days": days, "ids": ids})


def recheck_all(
    conn: psycopg.Connection,
    payload: dict,
    *,
    retriever,
    llm,
    threshold: float,
    progress: Callable[[int, int], None],
) -> dict:
    """The job: re-check each id of `payload["ids"]` in turn. A group dismissed since
    the snapshot, or whose re-check fails, is counted in `failed` and the rest go on.
    Returns `{"resolved", "still", "failed": [public ids]}`."""
    ids = payload["ids"]
    total = len(ids)
    resolved = still = 0
    failed = []
    progress(0, total)
    for done, public_id in enumerate(ids, 1):
        try:
            outcome = recheck(conn, public_id, retriever, llm, threshold)
        except (NotFound, Unavailable):
            failed.append(public_id)
        else:
            if outcome["resolved"]:
                resolved += 1
            else:
                still += 1
        progress(done, total)
    return {"resolved": resolved, "still": still, "failed": failed}
