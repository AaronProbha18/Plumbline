"""Collections: named groups of documents; a document can be in several."""

import psycopg
from psycopg import errors

from plumbline.core.errors import Conflict, InvalidInput
from plumbline.core.ids import new_public_id

NAME_MAX = 100


class InvalidName(InvalidInput, ValueError):
    """A name that is empty or longer than 100 characters after trimming."""


class DuplicateName(Conflict, ValueError):
    """Another collection already has this name, ignoring case."""

    def __init__(self, message: str = "A collection with this name exists"):
        super().__init__(message)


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
        raise DuplicateName from None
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
        raise DuplicateName from None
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


def exists(conn: psycopg.Connection, public_id: str) -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM collections WHERE public_id = %s", (public_id,)
        ).fetchone()
        is not None
    )


def add_document(conn: psycopg.Connection, public_id: str, document_id: str) -> bool:
    """Put the document in the collection (idempotent); False if either is unknown."""
    cur = conn.execute(
        "INSERT INTO document_collections (document_id, collection_id)"
        " SELECT d.id, c.id FROM documents d, collections c"
        " WHERE d.public_id = %s AND c.public_id = %s"
        " ON CONFLICT DO NOTHING",
        (document_id, public_id),
    )
    return cur.rowcount == 1 or _both_exist(conn, public_id, document_id)


def remove_document(conn: psycopg.Connection, public_id: str, document_id: str) -> bool:
    """Take the document out of the collection (idempotent); False if either is unknown."""
    conn.execute(
        "DELETE FROM document_collections dc USING documents d, collections c"
        " WHERE dc.document_id = d.id AND dc.collection_id = c.id"
        " AND d.public_id = %s AND c.public_id = %s",
        (document_id, public_id),
    )
    return _both_exist(conn, public_id, document_id)


def _both_exist(conn: psycopg.Connection, public_id: str, document_id: str) -> bool:
    return (
        conn.execute(
            "SELECT (SELECT count(*) FROM collections WHERE public_id = %s)"
            " + (SELECT count(*) FROM documents WHERE public_id = %s)",
            (public_id, document_id),
        ).fetchone()[0]
        == 2
    )


def resolve_scope(
    conn: psycopg.Connection, public_ids: list[str] | None
) -> dict | None:
    """Collections named by a chat scope; None means All documents.

    Unknown ids are dropped, so a scope of only unknown ids has no documents.
    """
    if not public_ids:
        return None
    rows = conn.execute(
        "SELECT c.id, c.public_id, c.name, EXISTS (SELECT 1 FROM document_collections"
        " dc WHERE dc.collection_id = c.id) FROM collections c"
        " WHERE c.public_id = ANY(%s) ORDER BY lower(c.name), c.id",
        (list(public_ids),),
    ).fetchall()
    return {
        "pks": [r[0] for r in rows],
        "scope": [{"id": r[1], "name": r[2]} for r in rows],
        "has_documents": any(r[3] for r in rows),
    }


def of_documents(conn: psycopg.Connection) -> dict[str, list[dict]]:
    """Each document's collections, by document public id, ordered by name."""
    out: dict[str, list[dict]] = {}
    for doc, col, name in conn.execute(
        "SELECT d.public_id, c.public_id, c.name FROM document_collections dc"
        " JOIN documents d ON d.id = dc.document_id"
        " JOIN collections c ON c.id = dc.collection_id"
        " ORDER BY lower(c.name), c.id"
    ).fetchall():
        out.setdefault(doc, []).append({"id": col, "name": name})
    return out
