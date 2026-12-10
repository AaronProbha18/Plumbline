import inspect
import math

import psycopg
import pytest
from fake_embeddings import FixedEmbeddings

from plumbline.answering.graph import build_graph
from plumbline.answering.retrieval import DEFAULT_TOP_K
from plumbline.core.retrieval import Scope
from plumbline.evals.runner import run
from plumbline.infra.pgvector import PgVectorRetriever

pytestmark = pytest.mark.db


def _unit(degrees: float) -> list[float]:
    """8-dim vector at `degrees` from the x axis in the first two dims."""
    r = math.radians(degrees)
    return [math.cos(r), math.sin(r)] + [0.0] * 6


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def _seed(conn, *chunks: tuple[str, str, list[float]]):
    (doc,) = conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_A', repeat('a', 64), 'Manual', 'm.pdf', 'pdf') RETURNING id"
    ).fetchone()
    for i, (text, locator, vec) in enumerate(chunks):
        conn.execute(
            "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
            " VALUES (%s, %s, %s, %s, %s::vector)",
            (doc, i, text, locator, str(vec)),
        )


def test_returns_nearest_first(conn):
    _seed(
        conn,
        ("far", "p. 1", _unit(80)),
        ("near", "p. 2", _unit(10)),
        ("mid", "p. 3", _unit(45)),
    )

    retriever = PgVectorRetriever(conn, FixedEmbeddings(_unit(0)), model=None)

    results = retriever.retrieve("q", Scope(), DEFAULT_TOP_K)

    assert [r.text for r in results] == ["near", "mid", "far"]
    assert (results[0].document_id, results[0].title, results[0].locator) == (
        "doc_A",
        "Manual",
        "p. 2",
    )
    assert results[0].filename == "m.pdf"


def test_score_is_cosine_similarity(conn):
    _seed(conn, ("same", "p. 1", _unit(0)), ("orthogonal", "p. 2", _unit(90)))

    retriever = PgVectorRetriever(conn, FixedEmbeddings(_unit(0)), model=None)

    scores = {r.text: r.score for r in retriever.retrieve("q", Scope(), DEFAULT_TOP_K)}

    assert scores["same"] == pytest.approx(1.0, abs=1e-6)
    assert scores["orthogonal"] == pytest.approx(0.0, abs=1e-6)


def test_top_k_limits_results(conn):
    _seed(conn, *[(f"c{i}", "p. 1", _unit(i * 10)) for i in range(6)])

    retriever = PgVectorRetriever(conn, FixedEmbeddings(_unit(0)), model=None)

    assert len(retriever.retrieve("q", Scope(), 2)) == 2


def test_empty_index_returns_empty(conn):
    retriever = PgVectorRetriever(conn, FixedEmbeddings(_unit(0)), model=None)

    assert retriever.retrieve("q", Scope(), DEFAULT_TOP_K) == []


def _seed_scoped(conn):
    """Three docs, one chunk each, equally near the query: A in HR, B in IT, C in none."""
    cols = {}
    for name in ("hr", "it"):
        (cols[name],) = conn.execute(
            "INSERT INTO collections (public_id, name) VALUES (%s, %s) RETURNING id",
            (f"col_{name}", name),
        ).fetchone()
    for letter, col in (("a", "hr"), ("b", "it"), ("c", None)):
        (doc,) = conn.execute(
            "INSERT INTO documents (public_id, content_hash, title, filename,"
            " connector) VALUES (%s, repeat(%s, 64), %s, 'f.pdf', 'pdf') RETURNING id",
            (f"doc_{letter}", letter, letter),
        ).fetchone()
        conn.execute(
            "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
            " VALUES (%s, 0, %s, 'p. 1', %s::vector)",
            (doc, letter, str(_unit(0))),
        )
        if col:
            conn.execute(
                "INSERT INTO document_collections (document_id, collection_id)"
                " VALUES (%s, %s)",
                (doc, cols[col]),
            )
    return cols


def _texts(conn, scope):
    retriever = PgVectorRetriever(conn, FixedEmbeddings(_unit(0)), model=None)
    return sorted(r.text for r in retriever.retrieve("q", scope, DEFAULT_TOP_K))


def test_scope_returns_only_in_scope_passages(conn):
    cols = _seed_scoped(conn)

    assert _texts(conn, Scope((cols["hr"],))) == ["a"]
    assert _texts(conn, Scope((cols["hr"], cols["it"]))) == ["a", "b"]


def test_scope_filters_before_ranking(conn):
    cols = _seed_scoped(conn)
    # an out-of-scope chunk that is closer than the in-scope one must not crowd it out
    conn.execute(
        "UPDATE chunks SET embedding = %s::vector WHERE text = 'a'", (str(_unit(80)),)
    )

    retriever = PgVectorRetriever(conn, FixedEmbeddings(_unit(0)), model=None)
    got = retriever.retrieve("q", Scope((cols["hr"],)), 1)

    assert [r.text for r in got] == ["a"]


def test_empty_scope_returns_nothing_and_unsorted_only_unscoped(conn):
    cols = _seed_scoped(conn)

    assert _texts(conn, Scope(())) == []
    assert "c" not in _texts(conn, Scope(tuple(cols.values())))
    assert _texts(conn, Scope()) == [
        "a",
        "b",
        "c",
    ]  # unscoped unchanged, incl. Unsorted


def test_empty_collection_list_returns_nothing(conn):
    _seed(conn, ("only", "p. 1", _unit(0)))
    retriever = PgVectorRetriever(conn, FixedEmbeddings(_unit(0)), model=None)

    assert [r.text for r in retriever.retrieve("q", Scope(), DEFAULT_TOP_K)] == ["only"]
    assert retriever.retrieve("q", Scope(()), DEFAULT_TOP_K) == []


def test_one_default_top_k_serves_the_graph_and_the_eval_runner():
    defaults = {
        f.__name__: inspect.signature(f).parameters["top_k"].default
        for f in (build_graph, run)
    }

    assert defaults == dict.fromkeys(defaults, DEFAULT_TOP_K)
    assert DEFAULT_TOP_K == 5  # answers are unchanged


def test_only_documents_on_the_configured_model_are_ranked(conn):
    _seed(conn, ("old", "p. 1", _unit(0)))  # exact match, but model A
    (doc_b,) = conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector,"
        " embedding_model) VALUES ('doc_B', repeat('b', 64), 'New', 'n.pdf', 'pdf', 'b')"
        " RETURNING id"
    ).fetchone()
    conn.execute("UPDATE documents SET embedding_model = 'a' WHERE public_id = 'doc_A'")
    conn.execute(
        "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
        " VALUES (%s, 0, 'new', 'p. 1', %s::vector)",
        (doc_b, str(_unit(60))),
    )
    embeddings = FixedEmbeddings(_unit(0))

    only_b = PgVectorRetriever(conn, embeddings, model="b").retrieve("q", Scope(), 5)
    unfiltered = PgVectorRetriever(conn, embeddings, model=None).retrieve(
        "q", Scope(), 5
    )

    assert [r.text for r in only_b] == ["new"]
    assert [r.text for r in unfiltered] == ["old", "new"]  # no model configured
    assert (
        PgVectorRetriever(conn, embeddings, model="c").retrieve("q", Scope(), 5) == []
    )


def test_documents_with_no_model_recorded_are_still_searched(conn):
    """An upgrade leaves old documents with no model until the app fills it in."""
    _seed(conn, ("old", "p. 1", _unit(0)))  # doc_A: embedding_model NULL

    hits = PgVectorRetriever(conn, FixedEmbeddings(_unit(0)), model="b").retrieve(
        "q", Scope(), 5
    )

    assert [r.text for r in hits] == ["old"]
