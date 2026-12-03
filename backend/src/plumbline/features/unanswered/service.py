"""Questions the documents could not answer: listing, dismissing and the re-check."""

import psycopg

from plumbline.core.errors import InvalidInput, NotFound
from plumbline.features.unanswered import repo
from plumbline.features.unanswered.schemas import DismissRequest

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
