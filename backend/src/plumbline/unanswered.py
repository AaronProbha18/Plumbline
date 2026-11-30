"""Questions the documents could not answer: refusals and thumbs-down answers."""

import psycopg

from plumbline.ingestion import new_public_id

_KEY = r"lower(regexp_replace(btrim(a.question), '\s+', ' ', 'g'))"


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
  SELECT a.id, {_KEY} AS key, a.question, a.created_at, a.abstained, f.reason
  FROM answers a LEFT JOIN feedback f ON f.answer_id = a.id
  WHERE (a.abstained OR f.rating = 'down')
    AND (%(days)s::int IS NULL
         OR a.created_at >= now() - make_interval(days => %(days)s::int))
), latest AS (
  SELECT DISTINCT ON (key) key, question, abstained, reason
  FROM ev ORDER BY key, created_at DESC, id DESC
), agg AS (
  SELECT key, count(*) AS n, max(created_at) AS last_at FROM ev GROUP BY key
)
SELECT uq.public_id, l.question, agg.n, agg.last_at,
       CASE WHEN l.abstained THEN 'not_in_documents' ELSE 'marked_wrong' END,
       CASE WHEN l.abstained THEN NULL ELSE l.reason END,
       uq.dismissal_reason
FROM latest l JOIN agg USING (key) JOIN unanswered_questions uq USING (key)
WHERE (uq.dismissed_at IS NOT NULL) = %(dismissed)s
ORDER BY agg.last_at DESC, l.key
"""


def list_groups(
    conn: psycopg.Connection, days: int | None, dismissed: bool = False
) -> list[dict]:
    """Groups, newest last_asked_at first; `days` None means all time.

    Only dismissed groups when `dismissed`, otherwise only the others.
    """
    # ponytail: unbounded; add a LIMIT when the list gets long
    keys = (
        "id",
        "question",
        "count",
        "last_asked_at",
        "reason",
        "feedback_reason",
        "dismissal_reason",
    )
    rows = conn.execute(_QUERY, {"days": days, "dismissed": dismissed}).fetchall()
    return [dict(zip(keys, row)) for row in rows]
