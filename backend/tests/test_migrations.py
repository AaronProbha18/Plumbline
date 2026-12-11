from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config

pytestmark = [pytest.mark.db, pytest.mark.fresh_schema]

INI = Path(__file__).parents[1] / "alembic.ini"


def _query(url, sql, *args):
    with psycopg.connect(url) as conn:
        return conn.execute(sql, args).fetchall()


def test_upgrade_creates_schema(migrate, database_url):
    migrate()

    embedding_type = _query(
        database_url,
        "SELECT format_type(atttypid, atttypmod) FROM pg_attribute"
        " WHERE attrelid = 'chunks'::regclass AND attname = 'embedding'",
    )
    uniques = _query(
        database_url,
        "SELECT pg_get_constraintdef(oid) FROM pg_constraint"
        " WHERE contype = 'u' AND conrelid IN ('documents'::regclass, 'chunks'::regclass)",
    )
    assert embedding_type == [("vector(8)",)]
    assert {u for (u,) in uniques} >= {
        "UNIQUE (content_hash)",
        "UNIQUE (public_id)",
        "UNIQUE (document_id, ordinal)",
    }


def test_chunks_cascade_with_document(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        (doc_id,) = conn.execute(
            "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
            " VALUES ('doc_x', repeat('a', 64), 't', 'f.pdf', 'pdf') RETURNING id"
        ).fetchone()
        conn.execute(
            "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
            " VALUES (%s, 0, 'x', 'p. 1', '[0,0,0,0,0,0,0,1]')",
            (doc_id,),
        )
        conn.execute("DELETE FROM documents WHERE id = %s", (doc_id,))
        (count,) = conn.execute("SELECT count(*) FROM chunks").fetchone()

    assert count == 0


def test_downgrade_removes_tables(migrate, database_url):
    migrate()
    command.downgrade(Config(INI), "base")

    tables = _query(
        database_url,
        "SELECT to_regclass('documents'), to_regclass('chunks'),"
        " to_regclass('answers'), to_regclass('feedback'), to_regclass('conversations'),"
        " to_regclass('unanswered_questions')",
    )
    assert tables == [(None, None, None, None, None, None)]
    migrate()  # upgrades cleanly again


def _answer(conn):
    return conn.execute(
        "INSERT INTO answers (public_id, question, answer, abstained, citations,"
        " chat_model, embedding_model, abstain_threshold)"
        " VALUES ('ans_x', 'q', 'a', false, '[]', 'm', 'e', 0.5) RETURNING id"
    ).fetchone()[0]


def test_feedback_is_unique_per_answer_and_cascades(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        answer_id = _answer(conn)
        conn.execute(
            "INSERT INTO feedback (answer_id, rating) VALUES (%s, 'up')", (answer_id,)
        )
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(
                "INSERT INTO feedback (answer_id, rating) VALUES (%s, 'down')",
                (answer_id,),
            )
        conn.rollback()

    with psycopg.connect(database_url) as conn:
        conn.execute("DELETE FROM answers WHERE id = %s", (answer_id,))
        (count,) = conn.execute("SELECT count(*) FROM feedback").fetchone()
    assert count == 0


@pytest.mark.parametrize(
    "rating, reason, comment",
    [
        ("up", "wrong", None),  # reason only allowed with down
        ("down", "bogus", None),
        ("sideways", None, None),
        ("down", None, "x" * 2001),
    ],
)
def test_feedback_checks_reject(migrate, database_url, rating, reason, comment):
    migrate()
    with psycopg.connect(database_url) as conn:
        answer_id = _answer(conn)
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute(
                "INSERT INTO feedback (answer_id, rating, reason, comment)"
                " VALUES (%s, %s, %s, %s)",
                (answer_id, rating, reason, comment),
            )


def test_feedback_checks_accept_valid(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        answer_id = _answer(conn)
        conn.execute(
            "INSERT INTO feedback (answer_id, rating, reason, comment)"
            " VALUES (%s, 'down', 'should_have_answered', %s)",
            (answer_id, "x" * 2000),
        )


def test_downgrade_one_step_keeps_answers(migrate, database_url):
    migrate()
    command.downgrade(Config(INI), "0002")

    cols = _query(
        database_url,
        "SELECT column_name FROM information_schema.columns WHERE table_name = 'answers'",
    )
    assert "conversation_id" not in {c for (c,) in cols}
    assert _query(database_url, "SELECT to_regclass('conversations')") == [(None,)]
    migrate()  # upgrades cleanly again


def test_deleting_a_conversation_keeps_its_answers(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        (conv_id,) = conn.execute(
            "INSERT INTO conversations (public_id, title) VALUES ('conv_x', 't') RETURNING id"
        ).fetchone()
        answer_id = _answer(conn)
        conn.execute(
            "UPDATE answers SET conversation_id = %s WHERE id = %s",
            (conv_id, answer_id),
        )
        conn.execute("DELETE FROM conversations WHERE id = %s", (conv_id,))
        row = conn.execute(
            "SELECT conversation_id FROM answers WHERE id = %s", (answer_id,)
        ).fetchone()

    assert row == (None,)


@pytest.mark.parametrize(
    "title, ok", [("", False), ("x" * 201, False), ("x" * 200, True)]
)
def test_conversation_title_length(migrate, database_url, title, ok):
    migrate()
    with psycopg.connect(database_url) as conn:
        insert = "INSERT INTO conversations (public_id, title) VALUES ('conv_x', %s)"
        if ok:
            conn.execute(insert, (title,))
        else:
            with pytest.raises(psycopg.errors.CheckViolation):
                conn.execute(insert, (title,))


def test_downgrade_0004_drops_unanswered_questions(migrate, database_url):
    migrate()
    command.downgrade(Config(INI), "0003")

    assert _query(database_url, "SELECT to_regclass('unanswered_questions')") == [
        (None,)
    ]
    migrate()  # upgrades cleanly again


def test_unanswered_backfill(migrate, database_url):
    migrate("0003")
    with psycopg.connect(database_url) as conn:
        for pid, q, abstained in [
            ("ans_1", "Refund  policy?", True),
            ("ans_2", " refund policy? ", True),
            ("ans_3", "Wrong one", False),  # thumbs down below
            ("ans_4", "Good one", False),  # thumbs up below
            ("ans_5", "Plain answer", False),
        ]:
            conn.execute(
                "INSERT INTO answers (public_id, question, answer, abstained,"
                " citations, chat_model, embedding_model, abstain_threshold)"
                " VALUES (%s, %s, 'a', %s, '[]', 'm', 'e', 0.5)",
                (pid, q, abstained),
            )
        conn.execute(
            "INSERT INTO feedback (answer_id, rating)"
            " SELECT id, CASE WHEN public_id = 'ans_3' THEN 'down' ELSE 'up' END"
            " FROM answers WHERE public_id IN ('ans_3', 'ans_4')"
        )

    migrate()

    rows = _query(
        database_url,
        "SELECT key, public_id, dismissed_at FROM unanswered_questions ORDER BY key",
    )
    assert [r[0] for r in rows] == ["refund policy?", "wrong one"]
    assert all(r[1].startswith("uq_") and len(r[1]) == 29 for r in rows)
    assert all(r[2] is None for r in rows)


@pytest.mark.parametrize(
    "reason, note, ok",
    [
        ("bogus", None, False),
        ("fixed", "x" * 501, False),
        ("fixed", "x" * 500, True),
        (None, None, True),
    ],
)
def test_unanswered_questions_checks(migrate, database_url, reason, note, ok):
    migrate()
    with psycopg.connect(database_url) as conn:
        insert = (
            "INSERT INTO unanswered_questions (public_id, key, dismissal_reason,"
            " dismissal_note) VALUES ('uq_x', 'q', %s, %s)"
        )
        if ok:
            conn.execute(insert, (reason, note))
        else:
            with pytest.raises(psycopg.errors.CheckViolation):
                conn.execute(insert, (reason, note))


def test_unanswered_questions_key_is_unique(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        conn.execute(
            "INSERT INTO unanswered_questions (public_id, key) VALUES ('uq_a', 'q')"
        )
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(
                "INSERT INTO unanswered_questions (public_id, key) VALUES ('uq_b', 'q')"
            )


_JOB = "INSERT INTO jobs (public_id, kind, state, payload) VALUES (%s, %s, %s, '{}')"


def test_jobs_allow_one_active_job_per_kind(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        conn.execute(_JOB, ("job_a", "recheck_all", "running"))
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(_JOB, ("job_b", "recheck_all", "queued"))
        conn.rollback()
        conn.execute("UPDATE jobs SET state = 'succeeded' WHERE public_id = 'job_a'")
        conn.execute(_JOB, ("job_c", "recheck_all", "queued"))  # allowed once finished
        conn.execute(_JOB, ("job_d", "recheck_all", "failed"))  # finished rows pile up


def test_jobs_runner_id_is_optional(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        conn.execute(_JOB, ("job_n", "recheck_all", "failed"))
        conn.execute(
            "INSERT INTO jobs (public_id, kind, state, payload, runner_id)"
            " VALUES ('job_u', 'recheck_all', 'failed', '{}', 'runner-1')"
        )
        assert conn.execute("SELECT count(runner_id) FROM jobs").fetchone() == (1,)


@pytest.mark.parametrize("kind, state", [("bogus", "queued"), ("recheck_all", "bogus")])
def test_jobs_checks_reject(migrate, database_url, kind, state):
    migrate()
    with (
        psycopg.connect(database_url) as conn,
        pytest.raises(psycopg.errors.CheckViolation),
    ):
        conn.execute(_JOB, ("job_x", kind, state))


def test_downgrade_0008_drops_jobs(migrate, database_url):
    migrate()
    command.downgrade(Config(INI), "0007")

    assert _query(database_url, "SELECT to_regclass('jobs')") == [(None,)]
    migrate()  # upgrades cleanly again


def test_missing_dim_fails_clearly(migrate, monkeypatch):
    monkeypatch.delenv("PLUMBLINE_EMBEDDING_DIM")

    with pytest.raises(RuntimeError, match="PLUMBLINE_EMBEDDING_DIM"):
        migrate()


def test_downgrade_0005_drops_resolution_columns(migrate, database_url):
    migrate()
    command.downgrade(Config(INI), "0004")

    cols = _query(
        database_url,
        "SELECT column_name FROM information_schema.columns"
        " WHERE table_name = 'unanswered_questions'",
    )
    assert {c for (c,) in cols}.isdisjoint(
        {
            "resolved_at",
            "resolved_document_id",
            "resolved_document_title",
            "last_rechecked_at",
        }
    )
    migrate()  # upgrades cleanly again


def test_deleting_the_resolving_document_keeps_the_title(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        (doc_id,) = conn.execute(
            "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
            " VALUES ('doc_x', repeat('a', 64), 't', 'f.pdf', 'pdf') RETURNING id"
        ).fetchone()
        conn.execute(
            "INSERT INTO unanswered_questions (public_id, key, resolved_at,"
            " resolved_document_id, resolved_document_title)"
            " VALUES ('uq_x', 'q', now(), %s, 'Leave policy')",
            (doc_id,),
        )
        conn.execute("DELETE FROM documents WHERE id = %s", (doc_id,))
        row = conn.execute(
            "SELECT resolved_document_id, resolved_document_title"
            " FROM unanswered_questions"
        ).fetchone()

    assert row == (None, "Leave policy")


def test_downgrade_0006_drops_collections(migrate, database_url):
    migrate()
    command.downgrade(Config(INI), "0005")

    assert _query(
        database_url,
        "SELECT to_regclass('collections'), to_regclass('document_collections')",
    ) == [(None, None)]
    migrate()  # upgrades cleanly again


@pytest.mark.parametrize(
    "first, second",
    [("HR Policies", "hr policies"), ("a", "A")],
)
def test_collection_name_is_unique_ignoring_case(migrate, database_url, first, second):
    migrate()
    with psycopg.connect(database_url) as conn:
        conn.execute(
            "INSERT INTO collections (public_id, name) VALUES ('col_a', %s)", (first,)
        )
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(
                "INSERT INTO collections (public_id, name) VALUES ('col_b', %s)",
                (second,),
            )


@pytest.mark.parametrize(
    "name, ok",
    [("", False), (" x", False), ("x ", False), ("x" * 101, False), ("x" * 100, True)],
)
def test_collection_name_check(migrate, database_url, name, ok):
    migrate()
    with psycopg.connect(database_url) as conn:
        insert = "INSERT INTO collections (public_id, name) VALUES ('col_x', %s)"
        if ok:
            conn.execute(insert, (name,))
        else:
            with pytest.raises(psycopg.errors.CheckViolation):
                conn.execute(insert, (name,))


def test_membership_cascades_from_both_sides(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        doc_ids = [
            conn.execute(
                "INSERT INTO documents (public_id, content_hash, title, filename,"
                " connector) VALUES (%s, repeat(%s, 64), 't', 'f.pdf', 'pdf')"
                " RETURNING id",
                (f"doc_{h}", h),
            ).fetchone()[0]
            for h in "ab"
        ]
        col_ids = [
            conn.execute(
                "INSERT INTO collections (public_id, name) VALUES (%s, %s) RETURNING id",
                (f"col_{n}", n),
            ).fetchone()[0]
            for n in "xy"
        ]
        for d, c in [(doc_ids[0], col_ids[0]), (doc_ids[1], col_ids[1])]:
            conn.execute(
                "INSERT INTO document_collections (document_id, collection_id)"
                " VALUES (%s, %s)",
                (d, c),
            )
        with pytest.raises(psycopg.errors.UniqueViolation), conn.transaction():
            conn.execute(
                "INSERT INTO document_collections (document_id, collection_id)"
                " VALUES (%s, %s)",
                (doc_ids[0], col_ids[0]),
            )

    with psycopg.connect(database_url) as conn:
        conn.execute("DELETE FROM collections WHERE name = 'x'")  # keeps its document
        (docs,) = conn.execute("SELECT count(*) FROM documents").fetchone()
        conn.execute("DELETE FROM documents WHERE content_hash = repeat('b', 64)")
        (members,) = conn.execute(
            "SELECT count(*) FROM document_collections"
        ).fetchone()

    assert (docs, members) == (2, 0)


def test_scope_columns_are_nullable_jsonb_and_downgrade_drops_them(
    migrate, database_url
):
    migrate()
    cols = _query(
        database_url,
        "SELECT table_name, data_type, is_nullable FROM information_schema.columns"
        " WHERE column_name = 'scope' ORDER BY table_name",
    )
    assert cols == [("answers", "jsonb", "YES"), ("conversations", "jsonb", "YES")]

    command.downgrade(Config(INI), "0006")
    assert _query(
        database_url,
        "SELECT count(*) FROM information_schema.columns WHERE column_name = 'scope'",
    ) == [(0,)]
    migrate()  # upgrades cleanly again


def _doc_chunk(conn):
    (doc_id,) = conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES ('doc_s', repeat('a', 64), 't', 'f.pdf', 'pdf') RETURNING id"
    ).fetchone()
    (chunk_id,) = conn.execute(
        "INSERT INTO chunks (document_id, ordinal, text, locator, embedding)"
        " VALUES (%s, 0, 'x', 'p. 1', '[0,0,0,0,0,0,0,1]') RETURNING id",
        (doc_id,),
    ).fetchone()
    return doc_id, chunk_id


_QUESTION = (
    "INSERT INTO starter_questions (document_id, chunk_id, question)"
    " VALUES (%s, %s, %s)"
)


def test_deleting_a_document_removes_its_starter_rows(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        doc_id, chunk_id = _doc_chunk(conn)
        conn.execute(_QUESTION, (doc_id, chunk_id, "What is the leave policy?"))
        conn.execute(
            "INSERT INTO starter_question_runs (document_id, generated, kept)"
            " VALUES (%s, 3, 1)",
            (doc_id,),
        )
        conn.execute("DELETE FROM documents WHERE id = %s", (doc_id,))
        counts = conn.execute(
            "SELECT (SELECT count(*) FROM starter_questions),"
            " (SELECT count(*) FROM starter_question_runs)"
        ).fetchone()

    assert counts == (0, 0)


def test_deleting_a_chunk_removes_its_questions(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        doc_id, chunk_id = _doc_chunk(conn)
        conn.execute(_QUESTION, (doc_id, chunk_id, "What is the leave policy?"))
        conn.execute("DELETE FROM chunks WHERE id = %s", (chunk_id,))
        (count,) = conn.execute("SELECT count(*) FROM starter_questions").fetchone()

    assert count == 0


@pytest.mark.parametrize(
    "question, ok", [("", False), ("x" * 301, False), ("x", True), ("x" * 300, True)]
)
def test_starter_question_length_check(migrate, database_url, question, ok):
    migrate()
    with psycopg.connect(database_url) as conn:
        doc_id, chunk_id = _doc_chunk(conn)
        if ok:
            conn.execute(_QUESTION, (doc_id, chunk_id, question))
        else:
            with pytest.raises(psycopg.errors.CheckViolation):
                conn.execute(_QUESTION, (doc_id, chunk_id, question))


def test_one_run_row_per_document(migrate, database_url):
    migrate()
    run = "INSERT INTO starter_question_runs (document_id, generated, kept) VALUES (%s, 0, 0)"
    with psycopg.connect(database_url) as conn:
        doc_id, _ = _doc_chunk(conn)
        conn.execute(run, (doc_id,))
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(run, (doc_id,))


def test_starter_questions_job_kind_and_downgrade_0009(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        conn.execute(_JOB, ("job_s", "starter_questions", "queued"))
    with psycopg.connect(database_url) as conn:
        conn.execute("DELETE FROM jobs")

    command.downgrade(Config(INI), "0008")

    assert _query(
        database_url,
        "SELECT to_regclass('starter_questions'), to_regclass('starter_question_runs')",
    ) == [(None, None)]
    with (
        psycopg.connect(database_url) as conn,
        pytest.raises(psycopg.errors.CheckViolation),
    ):
        conn.execute(_JOB, ("job_t", "starter_questions", "queued"))
    migrate()  # upgrades cleanly again


def test_a_failure_only_run_row_is_unprocessed_and_cascades(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        doc_id, _ = _doc_chunk(conn)
        conn.execute(
            "INSERT INTO starter_question_runs (document_id) VALUES (%s)", (doc_id,)
        )
        row = conn.execute(
            "SELECT processed_at, generated, kept, failed_attempts"
            " FROM starter_question_runs"
        ).fetchone()
        conn.execute("DELETE FROM documents WHERE id = %s", (doc_id,))
        (count,) = conn.execute("SELECT count(*) FROM starter_question_runs").fetchone()

    assert row == (None, 0, 0, 0)  # not processed until processed_at is set
    assert count == 0


@pytest.mark.parametrize(
    "values, ok",
    [
        ("processed_at = NULL, failed_attempts = 2", True),
        ("processed_at = now(), failed_attempts = 3", True),
        ("processed_at = NULL, failed_attempts = 3", False),  # 3 failures = processed
        ("processed_at = now(), failed_attempts = 4", False),
        ("processed_at = now(), failed_attempts = -1", False),
    ],
)
def test_run_row_failed_attempts_checks(migrate, database_url, values, ok):
    migrate()
    with psycopg.connect(database_url) as conn:
        doc_id, _ = _doc_chunk(conn)
        conn.execute(
            "INSERT INTO starter_question_runs (document_id) VALUES (%s)", (doc_id,)
        )
        update = f"UPDATE starter_question_runs SET {values} WHERE document_id = %s"
        if ok:
            conn.execute(update, (doc_id,))
        else:
            with pytest.raises(psycopg.errors.CheckViolation):
                conn.execute(update, (doc_id,))


_FK_INDEXES = {
    "starter_questions_chunk": ("starter_questions", "chunk_id"),
    "unanswered_questions_resolved_document": (
        "unanswered_questions",
        "resolved_document_id",
    ),
}


def _fk_indexes(database_url):
    """{index name: (table, columns)} from the catalog, no schema or text formatting."""
    rows = _query(
        database_url,
        """
        SELECT i.relname, t.relname, array_agg(a.attname ORDER BY k.ord)
        FROM pg_index x
        JOIN pg_class i ON i.oid = x.indexrelid
        JOIN pg_class t ON t.oid = x.indrelid
        CROSS JOIN LATERAL unnest(x.indkey) WITH ORDINALITY AS k(attnum, ord)
        JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = k.attnum
        WHERE i.relname = ANY(%s)
        GROUP BY i.relname, t.relname
        """,
        list(_FK_INDEXES),
    )
    return {name: (table, cols) for name, table, cols in rows}


def test_foreign_key_indexes_exist_at_head_and_roundtrip(migrate, database_url):
    migrate()
    expected = {n: (t, [c]) for n, (t, c) in _FK_INDEXES.items()}
    assert _fk_indexes(database_url) == expected

    command.downgrade(Config(INI), "0009")
    assert _fk_indexes(database_url) == {}

    migrate()
    assert _fk_indexes(database_url) == expected


def _embedding_model_columns(database_url):
    return _query(
        database_url,
        "SELECT data_type, is_nullable FROM information_schema.columns"
        " WHERE table_name = 'documents' AND column_name = 'embedding_model'",
    )


def test_embedding_model_is_nullable_and_existing_rows_stay_null(migrate, database_url):
    migrate("0010")
    assert _embedding_model_columns(database_url) == []
    with psycopg.connect(database_url) as conn:
        conn.execute(
            "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
            " VALUES ('doc_old', repeat('a', 64), 't', 'f.pdf', 'pdf')"
        )

    migrate()

    assert _embedding_model_columns(database_url) == [("text", "YES")]
    assert _query(database_url, "SELECT embedding_model FROM documents") == [(None,)]


def test_downgrade_0011_drops_embedding_model(migrate, database_url):
    migrate()
    command.downgrade(Config(INI), "0010")

    assert _embedding_model_columns(database_url) == []
    migrate()  # upgrades cleanly again
    assert _embedding_model_columns(database_url) == [("text", "YES")]


def test_one_active_job_per_kind_covers_re_embed(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        conn.execute(_JOB, ("job_r1", "re_embed", "running"))
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(_JOB, ("job_r2", "re_embed", "queued"))


def test_downgrade_0012_refuses_while_re_embed_jobs_exist(migrate, database_url):
    migrate()
    with psycopg.connect(database_url) as conn:
        conn.execute(_JOB, ("job_r1", "re_embed", "succeeded"))

    with pytest.raises(Exception, match="delete re_embed jobs first"):
        command.downgrade(Config(INI), "0011")

    with psycopg.connect(database_url) as conn:
        conn.execute("DELETE FROM jobs")
    command.downgrade(Config(INI), "0011")
    with (
        psycopg.connect(database_url) as conn,
        pytest.raises(psycopg.errors.CheckViolation),
    ):
        conn.execute(_JOB, ("job_r3", "re_embed", "queued"))
    migrate()  # upgrades cleanly again
