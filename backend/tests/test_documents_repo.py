import json

import psycopg
import pytest

from plumbline.features.documents import repo

pytestmark = pytest.mark.db


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def _cite(n, doc, text="passage"):
    c = {"id": f"c{n}", "document_id": doc, "title": f"T-{doc}", "locator": f"p. {n}"}
    return c if text is None else {**c, "text": f"{text} {n}"}


def _without_text(cite):
    return {k: v for k, v in cite.items() if k != "text"}


def _answer(conn, public_id, citations):
    conn.execute(
        "INSERT INTO answers (public_id, question, answer, abstained, citations,"
        " chat_model, embedding_model, abstain_threshold)"
        " VALUES (%s, 'q', 'a', false, %s::jsonb, 'm', 'e', 0.3)",
        (public_id, json.dumps(citations)),
    )


def _saved(conn, public_id):
    return conn.execute(
        "SELECT citations FROM answers WHERE public_id = %s", (public_id,)
    ).fetchone()[0]


def test_clear_saved_passages_drops_only_that_documents_text_and_keeps_order(conn):
    mixed = [_cite(1, "doc_d"), _cite(2, "doc_e"), _cite(3, "doc_d"), _cite(4, "doc_f")]
    only_others = [_cite(1, "doc_e"), _cite(2, "doc_f")]
    only_d_unsaved_text = [_cite(1, "doc_d", text=None)]
    _answer(conn, "ans_mixed", mixed)
    _answer(conn, "ans_others", only_others)
    _answer(conn, "ans_old", only_d_unsaved_text)
    _answer(conn, "ans_none", [])

    repo.clear_saved_passages(conn, "doc_d")

    assert _saved(conn, "ans_mixed") == [
        _without_text(mixed[0]),
        mixed[1],
        _without_text(mixed[2]),
        mixed[3],
    ]
    assert _saved(conn, "ans_others") == only_others
    assert _saved(conn, "ans_old") == only_d_unsaved_text
    assert _saved(conn, "ans_none") == []
