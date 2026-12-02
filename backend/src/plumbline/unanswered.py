"""Questions the documents could not answer: refusals and thumbs-down answers."""

from typing import Literal

import psycopg
from pydantic import BaseModel, Field

from plumbline.core.errors import InvalidInput
from plumbline.core.ids import new_public_id
from plumbline.graph import build_graph


class ReasonRequired(InvalidInput):
    """A Marked wrong group needs a dismissal reason."""


class DismissRequest(BaseModel):
    reason: Literal["fixed", "not_a_problem", "other"] | None = None
    note: str | None = Field(default=None, max_length=500)


LIMIT = 100

_KEY = r"lower(regexp_replace(btrim(a.question), '\s+', ' ', 'g'))"
# A refusal inside a scope says nothing about missing documents; a thumbs-down still counts.
_REFUSED = "(a.abstained AND a.scope IS NULL)"
_EVENT = f"({_REFUSED} OR f.rating = 'down')"


def ensure_row(conn: psycopg.Connection, answer_public_id: str) -> None:
    """Make sure the answer's question has an `unanswered_questions` row."""
    conn.execute(
        "INSERT INTO unanswered_questions (public_id, key)"
        f" SELECT %s, {_KEY} FROM answers a WHERE a.public_id = %s"
        " ON CONFLICT (key) DO NOTHING",
        (new_public_id("uq"), answer_public_id),
    )


_QUERY = f"""
WITH ev AS (
  SELECT a.id, {_KEY} AS key, a.question, a.created_at, {_REFUSED} AS abstained, f.reason
  FROM answers a LEFT JOIN feedback f ON f.answer_id = a.id
  WHERE {_EVENT}
    AND (%(days)s::int IS NULL
         OR a.created_at >= now() - make_interval(days => %(days)s::int))
), latest AS (
  SELECT DISTINCT ON (key) key, question, abstained, reason
  FROM ev ORDER BY key, created_at DESC, id DESC
), agg AS (
  SELECT key, count(*) AS n, max(created_at) AS last_at FROM ev GROUP BY key
), grp AS (
  SELECT uq.public_id, l.key, l.question, agg.n, agg.last_at,
         CASE WHEN l.abstained THEN 'not_in_documents' ELSE 'marked_wrong' END AS why,
         CASE WHEN l.abstained THEN NULL ELSE l.reason END AS fb_reason,
         uq.dismissal_reason, uq.dismissed_at, uq.resolved_at, uq.last_rechecked_at,
         (SELECT count(*) FROM ev WHERE ev.key = l.key
            AND ev.created_at > uq.dismissed_at) AS since
  FROM latest l JOIN agg USING (key) JOIN unanswered_questions uq USING (key)
)
SELECT public_id, question, n, last_at, why, fb_reason, dismissal_reason,
       dismissed_at, since,
       coalesce((SELECT max(created_at) FROM documents)
                > greatest(last_at, last_rechecked_at), false)
FROM grp WHERE resolved_at IS NULL OR last_at > resolved_at
ORDER BY last_at DESC, key
"""


def list_groups(
    conn: psycopg.Connection, days: int | None, dismissed: bool = False
) -> dict:
    """`{"items", "counts"}`: groups newest last_asked_at first, and the open and
    dismissed group counts for the range. `days` None means all time.

    Items are only the dismissed groups when `dismissed`, otherwise only the others,
    at most `LIMIT` of them; `counts` are the full totals.
    """
    # ponytail: the query still reads every group in the range; move to SQL LIMIT
    # plus a separate count query if that gets slow
    keys = (
        "id",
        "question",
        "count",
        "last_asked_at",
        "reason",
        "feedback_reason",
        "dismissal_reason",
        "dismissed_at",
        "count_since_dismissed",
        "may_be_answered",
    )
    rows = [
        dict(zip(keys, row)) for row in conn.execute(_QUERY, {"days": days}).fetchall()
    ]
    shown = [r for r in rows if (r["dismissed_at"] is not None) == dismissed]
    n_dismissed = sum(r["dismissed_at"] is not None for r in rows)
    return {
        "items": shown[:LIMIT],
        "counts": {"open": len(rows) - n_dismissed, "dismissed": n_dismissed},
    }


def dismiss(conn: psycopg.Connection, public_id: str, req: DismissRequest) -> bool:
    """Hide the group; False if no such id. Raises ReasonRequired for Marked wrong."""
    row = conn.execute(
        "SELECT key FROM unanswered_questions WHERE public_id = %s", (public_id,)
    ).fetchone()
    if row is None:
        return False
    (abstained,) = conn.execute(
        f"""
        SELECT {_REFUSED} FROM answers a LEFT JOIN feedback f ON f.answer_id = a.id
        WHERE {_KEY} = %s AND {_EVENT}
        ORDER BY a.created_at DESC, a.id DESC LIMIT 1
        """,
        row,
    ).fetchone() or (True,)
    if not abstained and req.reason is None:
        raise ReasonRequired("a reason is required for a Marked wrong question")
    conn.execute(
        "UPDATE unanswered_questions SET dismissed_at = now(),"
        " dismissal_reason = %s, dismissal_note = %s, updated_at = now()"
        " WHERE public_id = %s",
        (req.reason, req.note, public_id),
    )
    return True


def restore(conn: psycopg.Connection, public_id: str) -> bool:
    """Show the group again; False if no such id."""
    cur = conn.execute(
        "UPDATE unanswered_questions SET dismissed_at = NULL,"
        " dismissal_reason = NULL, dismissal_note = NULL, updated_at = now()"
        " WHERE public_id = %s",
        (public_id,),
    )
    return cur.rowcount == 1


def recheck(
    conn: psycopg.Connection, public_id: str, retriever, llm, threshold: float
) -> dict | None:
    """Ask the group's latest question through the chat pipeline, recording nothing
    but the outcome on the group. None if the id is unknown or dismissed.

    A cited answer resolves the group with its first citation's document; a refusal
    only stamps `last_rechecked_at`. Pipeline errors propagate with nothing written.
    """
    row = conn.execute(
        "SELECT key FROM unanswered_questions"
        " WHERE public_id = %s AND dismissed_at IS NULL",
        (public_id,),
    ).fetchone()
    if row is None:
        return None
    latest = conn.execute(
        f"""
        SELECT a.question FROM answers a LEFT JOIN feedback f ON f.answer_id = a.id
        WHERE {_KEY} = %s AND {_EVENT}
        ORDER BY a.created_at DESC, a.id DESC LIMIT 1
        """,
        row,
    ).fetchone()
    if latest is None:
        return None
    result = build_graph(retriever, llm, threshold).invoke({"question": latest[0]})
    if result["abstained"] or not result["citations"]:
        conn.execute(
            "UPDATE unanswered_questions SET last_rechecked_at = now(),"
            " updated_at = now() WHERE public_id = %s",
            (public_id,),
        )
        return {"resolved": False}
    first = result["citations"][0]
    conn.execute(
        "UPDATE unanswered_questions SET resolved_at = now(), last_rechecked_at = now(),"
        " resolved_document_id = (SELECT id FROM documents WHERE public_id = %s),"
        " resolved_document_title = %s, updated_at = now() WHERE public_id = %s",
        (first["document_id"], first["title"], public_id),
    )
    return {"resolved": True, "document_title": first["title"]}
