"""One-document processing against a real database, with a scripted model and fake embeddings."""

import math
from types import SimpleNamespace

import psycopg
import pytest
from psycopg.pq import TransactionStatus

from plumbline.features.starter_questions import repo, service
from plumbline.infra.pgvector import PgVectorRetriever

pytestmark = pytest.mark.db

THRESHOLD = 0.5
ONE = "What is in passage one?"
TOP_K = 5  # what the service is given; answering's own value is retrieval.DEFAULT_TOP_K
ORTHOGONAL = [0.0, 0.0, 1.0] + [0.0] * 5  # score 0 against every seeded chunk


def _unit(degrees: float) -> list[float]:
    """8-dim vector `degrees` from the x axis in the first two dims."""
    r = math.radians(degrees)
    return [math.cos(r), math.sin(r)] + [0.0] * 6


class MapEmbeddings:
    """A chosen vector per question text."""

    def __init__(self, vectors):
        self.vectors = vectors

    def embed_query(self, text):
        return self.vectors[text]


class ScriptedModel:
    def __init__(self, reply="", on_call=None):
        self.reply, self.on_call, self.prompts = reply, on_call, []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        if self.on_call:
            self.on_call()
        if isinstance(self.reply, Exception):
            raise self.reply
        return SimpleNamespace(content=self.reply)


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def _seed(conn, angles, public_id="doc_A", hash_="a"):
    """A document whose chunk i has text `Passage i.` and a vector at angles[i]."""
    (doc,) = conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES (%s, repeat(%s, 64), 'Manual', 'm.pdf', 'pdf') RETURNING id",
        (public_id, hash_),
    ).fetchone()
    for i, degrees in enumerate(angles):
        conn.execute(
            "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
            " VALUES (%s, %s, %s, %s, %s::vector)",
            (doc, i, f"Passage {i}.", f"p. {i}", str(_unit(degrees))),
        )
    return doc


def _retriever(conn, vectors):
    return PgVectorRetriever(conn, MapEmbeddings(vectors), model=None)


def _stored(conn):
    return conn.execute(
        "SELECT q.question, c.ordinal FROM starter_questions q"
        " JOIN chunks c ON c.id = q.chunk_id ORDER BY q.id"
    ).fetchall()


def _run_row(conn, doc):
    return conn.execute(
        "SELECT generated, kept FROM starter_question_runs WHERE document_id = %s",
        (doc,),
    ).fetchone()


def test_keeps_questions_that_clear_the_threshold_and_retrieve_their_source(conn):
    doc = _seed(conn, [0, 40, 80])
    model = ScriptedModel(f"{ONE} [1]\nWhat is in passage two? [2]")
    vectors = {ONE: _unit(0), "What is in passage two?": _unit(40)}

    out = service.process_document(
        conn, doc, model, _retriever(conn, vectors), THRESHOLD, TOP_K
    )

    assert out == (2, 2)
    assert _stored(conn) == [(ONE, 0), ("What is in passage two?", 1)]
    assert _run_row(conn, doc) == (2, 2)


def test_drops_a_question_whose_top_score_is_below_the_threshold(conn):
    doc = _seed(conn, [0, 40, 80])  # 3 chunks: the source is always in the top 5

    out = service.process_document(
        conn,
        doc,
        ScriptedModel("Unrelated? [1]"),
        _retriever(conn, {"Unrelated?": ORTHOGONAL}),
        THRESHOLD,
        TOP_K,
    )

    assert out == (1, 0)
    assert _stored(conn) == []


def test_drops_a_question_whose_source_chunk_is_not_in_the_top_five(conn):
    doc = _seed(conn, [0, 12, 24, 36, 48, 60, 72, 84])  # 8 chunks: sends 0, 2, 4, 6
    model = ScriptedModel("Near the far end? [1]\nNear the source? [3]")
    vectors = {
        "Near the far end?": _unit(
            90
        ),  # top 5 are chunks 7..3: its source, chunk 0, is out
        "Near the source?": _unit(48),  # [3] is chunk 4 (48 degrees): in the top 5
    }

    out = service.process_document(
        conn, doc, model, _retriever(conn, vectors), THRESHOLD, TOP_K
    )

    assert out == (2, 1)
    assert _stored(conn) == [("Near the source?", 4)]


def test_zero_kept_still_writes_the_run_row(conn):
    doc = _seed(conn, [0, 40, 80])

    out = service.process_document(
        conn, doc, ScriptedModel("no tags here"), None, 0, TOP_K
    )

    assert out == (0, 0)
    assert _stored(conn) == []
    assert _run_row(conn, doc) == (0, 0)
    assert repo.next_unprocessed(conn) is None


def test_model_and_retrieval_run_outside_any_transaction(conn):
    doc = _seed(conn, [0, 40, 80])
    seen = []

    class Retriever(PgVectorRetriever):
        def retrieve(self, question, scope, top_k):
            seen.append(conn.info.transaction_status)
            return super().retrieve(question, scope, top_k)

    retriever = Retriever(conn, MapEmbeddings({ONE: _unit(0)}), model=None)

    model = ScriptedModel(
        f"{ONE} [1]", on_call=lambda: seen.append(conn.info.transaction_status)
    )
    service.process_document(conn, doc, model, retriever, THRESHOLD, TOP_K)

    assert seen == [TransactionStatus.IDLE, TransactionStatus.IDLE]


def test_document_chunks_and_embeddings_are_unchanged(conn):
    doc = _seed(conn, [0, 40, 80])

    def snapshot():
        return (
            conn.execute("SELECT id, title, content_hash FROM documents").fetchall(),
            conn.execute(
                "SELECT id, ordinal, text, locator, embedding::text FROM chunks ORDER BY id"
            ).fetchall(),
        )

    before = snapshot()
    service.process_document(
        conn,
        doc,
        ScriptedModel(f"{ONE} [1]"),
        _retriever(conn, {ONE: _unit(0)}),
        THRESHOLD,
        TOP_K,
    )

    assert snapshot() == before


def test_a_model_error_stores_nothing_and_leaves_the_document_unprocessed(conn):
    doc = _seed(conn, [0, 40, 80])

    with pytest.raises(ConnectionError):
        service.process_document(
            conn, doc, ScriptedModel(ConnectionError("down")), None, THRESHOLD, TOP_K
        )

    assert _stored(conn) == [] and _run_row(conn, doc) is None
    assert repo.next_unprocessed(conn).pk == doc


def test_a_retrieval_error_stores_nothing(conn):
    doc = _seed(conn, [0, 40, 80])

    class Broken:
        def retrieve(self, question, scope, top_k):
            raise ConnectionError("embeddings down")

    broken = Broken()

    with pytest.raises(ConnectionError):
        service.process_document(
            conn, doc, ScriptedModel("A question? [1]"), broken, THRESHOLD, TOP_K
        )

    assert _stored(conn) == [] and _run_row(conn, doc) is None


def test_a_document_deleted_after_the_checks_writes_nothing(conn):
    doc = _seed(conn, [0, 40, 80])
    check = _retriever(conn, {ONE: _unit(0)})

    class RetrieverThenDelete:
        def retrieve(self, question, scope, top_k):
            found = check.retrieve(question, scope, top_k)  # the question passes ...
            conn.execute(
                "DELETE FROM documents WHERE id = %s", (doc,)
            )  # ... then it is gone
            return found

    retriever_then_delete = RetrieverThenDelete()

    out = service.process_document(
        conn, doc, ScriptedModel(f"{ONE} [1]"), retriever_then_delete, THRESHOLD, TOP_K
    )

    assert out == (1, 0)
    assert conn.execute("SELECT count(*) FROM starter_questions").fetchone() == (0,)
    assert conn.execute("SELECT count(*) FROM starter_question_runs").fetchone() == (0,)


def test_the_prompt_numbers_the_passages_and_asks_for_tagged_questions(conn):
    doc = _seed(conn, [0, 40, 80])
    model = ScriptedModel("")

    service.process_document(conn, doc, model, None, THRESHOLD, TOP_K)

    (prompt,) = model.prompts
    for i in (1, 2, 3):
        assert f"[{i}] Passage {i - 1}." in prompt
    assert "[4]" not in prompt
    assert "up to 3 questions" in prompt
    assert "ends with the number" in prompt


def test_the_retrieval_check_uses_the_top_k_it_is_given(conn):
    doc = _seed(conn, [0, 40, 80])
    asked = []
    check = _retriever(conn, {ONE: _unit(0)})

    class Recording:
        def retrieve(self, question, scope, top_k):
            asked.append(top_k)
            return check.retrieve(question, scope, top_k)

    recording = Recording()

    service.process_document(
        conn, doc, ScriptedModel(f"{ONE} [1]"), recording, THRESHOLD, 7
    )

    assert asked == [7]


WARNING = "parsed to 0 questions"


def _zero_warnings(caplog):
    return [r for r in caplog.records if WARNING in r.getMessage()]


def test_a_reply_parsing_to_zero_logs_only_its_length_and_the_drop_counts(conn, caplog):
    doc = _seed(conn, [0, 40, 80])
    reply = "1. Zebrafish migration?\n2. Quokka habitats?\n\n3. Axolotl diets?"

    with caplog.at_level("WARNING"):
        out = service.process_document(
            conn, doc, ScriptedModel(reply), None, THRESHOLD, TOP_K
        )

    assert out == (0, 0)
    (record,) = _zero_warnings(caplog)
    message = record.getMessage()
    assert message == (
        f"starter questions: document {doc} parsed to 0 questions:"
        f" reply_chars={len(reply)} lines=3 no_tag=3 out_of_range=0 empty=0"
        " too_long=0 copied=0 duplicate=0"
    )
    for word in ("Zebrafish", "Quokka", "Axolotl"):
        assert word not in caplog.text


def test_an_empty_reply_logs_length_zero(conn, caplog):
    doc = _seed(conn, [0, 40, 80])

    with caplog.at_level("WARNING"):
        service.process_document(conn, doc, ScriptedModel(""), None, THRESHOLD, TOP_K)

    (record,) = _zero_warnings(caplog)
    assert "reply_chars=0 lines=0 no_tag=0" in record.getMessage()


def test_a_reply_with_a_parsed_question_logs_nothing_from_this_path(conn, caplog):
    doc = _seed(conn, [0, 40, 80])
    reply = f"{ONE} [1]\nNo tag here"

    with caplog.at_level("WARNING"):
        service.process_document(
            conn,
            doc,
            ScriptedModel(reply),
            _retriever(conn, {ONE: _unit(0)}),
            THRESHOLD,
            TOP_K,
        )

    assert _zero_warnings(caplog) == []
