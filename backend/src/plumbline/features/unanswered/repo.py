"""Plain SQL for unanswered questions: one function per query, public-id rows."""

from dataclasses import dataclass
from datetime import datetime

import psycopg

from plumbline.core.ids import new_public_id


@dataclass(frozen=True)
class Group:
    public_id: str
    question: str
    count: int
    last_asked_at: datetime
    reason: str
    feedback_reason: str | None
    dismissal_reason: str | None
    dismissed_at: datetime | None
    count_since_dismissed: int
    may_be_answered: bool


_KEY = r"lower(regexp_replace(btrim(a.question), '\s+', ' ', 'g'))"
# A refusal inside a scope says nothing about missing documents; a thumbs-down still counts.
_REFUSED = "(a.abstained AND a.scope IS NULL)"
_EVENT = f"({_REFUSED} OR f.rating = 'down')"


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


def ensure_row(conn: psycopg.Connection, answer_public_id: str) -> None:
    """Make sure the answer's question has an `unanswered_questions` row."""
    conn.execute(
        "INSERT INTO unanswered_questions (public_id, key)"
        f" SELECT %s, {_KEY} FROM answers a WHERE a.public_id = %s"
        " ON CONFLICT (key) DO NOTHING",
        (new_public_id("uq"), answer_public_id),
    )


def list_rows(conn: psycopg.Connection, days: int | None) -> list[Group]:
    """Every group in the range, open and dismissed; `days` None means all time."""
    return [Group(*r) for r in conn.execute(_QUERY, {"days": days}).fetchall()]


def find_key(conn: psycopg.Connection, public_id: str) -> str | None:
    row = conn.execute(
        "SELECT key FROM unanswered_questions WHERE public_id = %s", (public_id,)
    ).fetchone()
    return row[0] if row else None


def find_open_key(conn: psycopg.Connection, public_id: str) -> str | None:
    """Like `find_key`, but None for a dismissed group."""
    row = conn.execute(
        "SELECT key FROM unanswered_questions"
        " WHERE public_id = %s AND dismissed_at IS NULL",
        (public_id,),
    ).fetchone()
    return row[0] if row else None


def latest_is_refusal(conn: psycopg.Connection, key: str) -> bool:
    """Whether the group's latest event is a refusal; True when it has none."""
    (abstained,) = conn.execute(
        f"""
        SELECT {_REFUSED} FROM answers a LEFT JOIN feedback f ON f.answer_id = a.id
        WHERE {_KEY} = %s AND {_EVENT}
        ORDER BY a.created_at DESC, a.id DESC LIMIT 1
        """,
        (key,),
    ).fetchone() or (True,)
    return abstained


def latest_question(conn: psycopg.Connection, key: str) -> str | None:
    row = conn.execute(
        f"""
        SELECT a.question FROM answers a LEFT JOIN feedback f ON f.answer_id = a.id
        WHERE {_KEY} = %s AND {_EVENT}
        ORDER BY a.created_at DESC, a.id DESC LIMIT 1
        """,
        (key,),
    ).fetchone()
    return row[0] if row else None


def mark_dismissed(
    conn: psycopg.Connection, public_id: str, reason: str | None, note: str | None
) -> None:
    conn.execute(
        "UPDATE unanswered_questions SET dismissed_at = now(),"
        " dismissal_reason = %s, dismissal_note = %s, updated_at = now()"
        " WHERE public_id = %s",
        (reason, note, public_id),
    )


def mark_restored(conn: psycopg.Connection, public_id: str) -> bool:
    """False when no such id."""
    cur = conn.execute(
        "UPDATE unanswered_questions SET dismissed_at = NULL,"
        " dismissal_reason = NULL, dismissal_note = NULL, updated_at = now()"
        " WHERE public_id = %s",
        (public_id,),
    )
    return cur.rowcount == 1


def mark_rechecked(conn: psycopg.Connection, public_id: str) -> None:
    conn.execute(
        "UPDATE unanswered_questions SET last_rechecked_at = now(),"
        " updated_at = now() WHERE public_id = %s",
        (public_id,),
    )


def mark_resolved(
    conn: psycopg.Connection, public_id: str, document_public_id: str, title: str
) -> None:
    conn.execute(
        "UPDATE unanswered_questions SET resolved_at = now(), last_rechecked_at = now(),"
        " resolved_document_id = (SELECT id FROM documents WHERE public_id = %s),"
        " resolved_document_title = %s, updated_at = now() WHERE public_id = %s",
        (document_public_id, title, public_id),
    )
