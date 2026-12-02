"""Plain SQL for collections: one function per query, rows with internal ids."""

from dataclasses import dataclass

import psycopg
from psycopg import errors

_NAME_INDEX = "collections_name_lower"


class DuplicateKey(Exception):
    """A UniqueViolation on the unique collection name index (ignoring case)."""


@dataclass(frozen=True)
class CollectionRow:
    id: int
    public_id: str
    name: str
    document_count: int


@dataclass(frozen=True)
class ScopeRow:
    id: int
    public_id: str
    name: str
    has_documents: bool


@dataclass(frozen=True)
class MembershipRow:
    document_public_id: str
    collection_public_id: str
    collection_name: str


def _translate(exc: errors.UniqueViolation) -> None:
    if exc.diag.constraint_name == _NAME_INDEX:
        raise DuplicateKey from exc
    raise exc


def list_all(conn: psycopg.Connection) -> list[CollectionRow]:
    rows = conn.execute(
        "SELECT c.id, c.public_id, c.name, count(dc.id) FROM collections c"
        " LEFT JOIN document_collections dc ON dc.collection_id = c.id"
        " GROUP BY c.id ORDER BY lower(c.name), c.id"
    ).fetchall()
    return [CollectionRow(*r) for r in rows]


def insert(conn: psycopg.Connection, public_id: str, name: str) -> None:
    """Raises DuplicateKey when the name is taken, ignoring case."""
    try:
        conn.execute(
            "INSERT INTO collections (public_id, name) VALUES (%s, %s)",
            (public_id, name),
        )
    except errors.UniqueViolation as exc:
        _translate(exc)


def update_name(
    conn: psycopg.Connection, public_id: str, name: str
) -> CollectionRow | None:
    """None when unknown. Raises DuplicateKey when the name is taken."""
    try:
        row = conn.execute(
            "UPDATE collections SET name = %s, updated_at = now()"
            " WHERE public_id = %s RETURNING id",
            (name, public_id),
        ).fetchone()
    except errors.UniqueViolation as exc:
        _translate(exc)
    if row is None:
        return None
    (count,) = conn.execute(
        "SELECT count(*) FROM document_collections WHERE collection_id = %s", (row[0],)
    ).fetchone()
    return CollectionRow(row[0], public_id, name, count)


def delete(conn: psycopg.Connection, public_id: str) -> bool:
    cur = conn.execute("DELETE FROM collections WHERE public_id = %s", (public_id,))
    return cur.rowcount == 1


def exists(conn: psycopg.Connection, public_id: str) -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM collections WHERE public_id = %s", (public_id,)
        ).fetchone()
        is not None
    )


def add_membership(conn: psycopg.Connection, public_id: str, document_id: str) -> bool:
    """True when a row was inserted; False when it existed or either id is unknown."""
    cur = conn.execute(
        "INSERT INTO document_collections (document_id, collection_id)"
        " SELECT d.id, c.id FROM documents d, collections c"
        " WHERE d.public_id = %s AND c.public_id = %s"
        " ON CONFLICT DO NOTHING",
        (document_id, public_id),
    )
    return cur.rowcount == 1


def remove_membership(
    conn: psycopg.Connection, public_id: str, document_id: str
) -> None:
    conn.execute(
        "DELETE FROM document_collections dc USING documents d, collections c"
        " WHERE dc.document_id = d.id AND dc.collection_id = c.id"
        " AND d.public_id = %s AND c.public_id = %s",
        (document_id, public_id),
    )


def both_exist(conn: psycopg.Connection, public_id: str, document_id: str) -> bool:
    return (
        conn.execute(
            "SELECT (SELECT count(*) FROM collections WHERE public_id = %s)"
            " + (SELECT count(*) FROM documents WHERE public_id = %s)",
            (public_id, document_id),
        ).fetchone()[0]
        == 2
    )


def scope_rows(conn: psycopg.Connection, public_ids: list[str]) -> list[ScopeRow]:
    rows = conn.execute(
        "SELECT c.id, c.public_id, c.name, EXISTS (SELECT 1 FROM document_collections"
        " dc WHERE dc.collection_id = c.id) FROM collections c"
        " WHERE c.public_id = ANY(%s) ORDER BY lower(c.name), c.id",
        (list(public_ids),),
    ).fetchall()
    return [ScopeRow(*r) for r in rows]


def memberships(conn: psycopg.Connection) -> list[MembershipRow]:
    rows = conn.execute(
        "SELECT d.public_id, c.public_id, c.name FROM document_collections dc"
        " JOIN documents d ON d.id = dc.document_id"
        " JOIN collections c ON c.id = dc.collection_id"
        " ORDER BY lower(c.name), c.id"
    ).fetchall()
    return [MembershipRow(*r) for r in rows]
