"""Collections: named groups of documents; a document can be in several."""

import psycopg
from psycopg import errors

from plumbline.ingestion import new_public_id

NAME_MAX = 100


class InvalidName(ValueError):
    """A name that is empty or longer than 100 characters after trimming."""


class DuplicateName(ValueError):
    """Another collection already has this name, ignoring case."""


def _clean(name: str) -> str:
    name = name.strip()
    if not 1 <= len(name) <= NAME_MAX:
        raise InvalidName(f"name must be 1-{NAME_MAX} characters")
    return name


def _row(public_id: str, name: str, count: int) -> dict:
    return {"id": public_id, "name": name, "document_count": count}


def list_all(conn: psycopg.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT c.public_id, c.name, count(dc.id) FROM collections c"
        " LEFT JOIN document_collections dc ON dc.collection_id = c.id"
        " GROUP BY c.id ORDER BY lower(c.name), c.id"
    ).fetchall()
    return [_row(*r) for r in rows]


def create(conn: psycopg.Connection, name: str) -> dict:
    """Insert a collection. Raises InvalidName or DuplicateName."""
    name = _clean(name)
    public_id = new_public_id("col")
    try:
        conn.execute(
            "INSERT INTO collections (public_id, name) VALUES (%s, %s)",
            (public_id, name),
        )
    except errors.UniqueViolation:
        raise DuplicateName(name) from None
    return _row(public_id, name, 0)


def rename(conn: psycopg.Connection, public_id: str, name: str) -> dict | None:
    """Rename; None when unknown. Raises InvalidName or DuplicateName."""
    name = _clean(name)
    try:
        row = conn.execute(
            "UPDATE collections SET name = %s, updated_at = now()"
            " WHERE public_id = %s RETURNING id",
            (name, public_id),
        ).fetchone()
    except errors.UniqueViolation:
        raise DuplicateName(name) from None
    if row is None:
        return None
    (count,) = conn.execute(
        "SELECT count(*) FROM document_collections WHERE collection_id = %s", (row[0],)
    ).fetchone()
    return _row(public_id, name, count)


def delete(conn: psycopg.Connection, public_id: str) -> bool:
    """Delete the collection; its documents stay."""
    cur = conn.execute("DELETE FROM collections WHERE public_id = %s", (public_id,))
    return cur.rowcount == 1
