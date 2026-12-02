"""Collections: named groups of documents; a document can be in several."""

import psycopg

from plumbline.core.errors import Conflict, InvalidInput, NotFound
from plumbline.core.ids import new_public_id
from plumbline.features.collections import repo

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


def _dict(row: repo.CollectionRow) -> dict:
    return {"id": row.public_id, "name": row.name, "document_count": row.document_count}


def list_all(conn: psycopg.Connection) -> list[dict]:
    return [_dict(r) for r in repo.list_all(conn)]


def create(conn: psycopg.Connection, name: str) -> dict:
    """Insert a collection. Raises InvalidName or DuplicateName."""
    name = _clean(name)
    public_id = new_public_id("col")
    try:
        repo.insert(conn, public_id, name)
    except repo.DuplicateKey:
        raise DuplicateName from None
    return {"id": public_id, "name": name, "document_count": 0}


def rename(conn: psycopg.Connection, public_id: str, name: str) -> dict:
    """Raises InvalidName, DuplicateName or NotFound."""
    name = _clean(name)
    try:
        row = repo.update_name(conn, public_id, name)
    except repo.DuplicateKey:
        raise DuplicateName from None
    if row is None:
        raise NotFound("Collection not found")
    return _dict(row)


def delete(conn: psycopg.Connection, public_id: str) -> None:
    """Delete the collection; its documents stay. Raises NotFound."""
    if not repo.delete(conn, public_id):
        raise NotFound("Collection not found")


def exists(conn: psycopg.Connection, public_id: str) -> bool:
    return repo.exists(conn, public_id)


def add_document(conn: psycopg.Connection, public_id: str, document_id: str) -> None:
    """Put the document in the collection (idempotent). Raises NotFound if either is unknown."""
    if not (
        repo.add_membership(conn, public_id, document_id)
        or repo.both_exist(conn, public_id, document_id)
    ):
        raise NotFound("Not found")


def remove_document(conn: psycopg.Connection, public_id: str, document_id: str) -> None:
    """Take the document out of the collection (idempotent). Raises NotFound if either is unknown."""
    repo.remove_membership(conn, public_id, document_id)
    if not repo.both_exist(conn, public_id, document_id):
        raise NotFound("Not found")


def resolve_scope(
    conn: psycopg.Connection, public_ids: list[str] | None
) -> dict | None:
    """Collections named by a chat scope; None means All documents.

    Unknown ids are dropped, so a scope of only unknown ids has no documents.
    """
    if not public_ids:
        return None
    rows = repo.scope_rows(conn, public_ids)
    return {
        "pks": [r.id for r in rows],
        "scope": [{"id": r.public_id, "name": r.name} for r in rows],
        "has_documents": any(r.has_documents for r in rows),
    }


def of_documents(conn: psycopg.Connection) -> dict[str, list[dict]]:
    """Each document's collections, by document public id, ordered by name."""
    out: dict[str, list[dict]] = {}
    for m in repo.memberships(conn):
        out.setdefault(m.document_public_id, []).append(
            {"id": m.collection_public_id, "name": m.collection_name}
        )
    return out
