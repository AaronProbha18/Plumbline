import psycopg
import pytest

from plumbline.core.errors import NotFound
from plumbline.features.feedback.schemas import FeedbackRequest
from plumbline.features.feedback.service import record_answer, save_feedback
from plumbline.features.unanswered.schemas import DismissRequest
from plumbline.features.unanswered.service import (
    LIMIT,
    ReasonRequired,
    dismiss,
    list_groups,
    restore,
)

pytestmark = pytest.mark.db


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def groups(conn, days, dismissed=False):
    return list_groups(conn, days, dismissed)["items"]


def _add(
    conn, question, *, abstained=True, rating=None, reason=None, age_days=0, scope=None
):
    pid = record_answer(
        conn,
        question,
        {"answer": "x", "citations": [], "abstained": abstained},
        chat_model="m",
        embedding_model="e",
        threshold=0.3,
        scope=scope,
    )
    conn.execute(
        "UPDATE answers SET created_at = now() - make_interval(days => %s)"
        " WHERE public_id = %s",
        (age_days, pid),
    )
    if rating:
        save_feedback(
            conn, FeedbackRequest(answer_id=pid, rating=rating, reason=reason)
        )
    return pid


def test_empty(conn):
    assert groups(conn, 30) == []


def test_items_are_capped_at_the_limit_newest_first(conn):
    for i in range(LIMIT + 1):
        _add(conn, f"Q{i}?", age_days=i)
    out = list_groups(conn, None)
    assert len(out["items"]) == LIMIT
    assert out["items"][0]["question"] == "Q0?"
    assert f"Q{LIMIT}?" not in [g["question"] for g in out["items"]]
    assert out["counts"] == {"open": LIMIT + 1, "dismissed": 0}


def test_fewer_than_the_limit_are_unchanged(conn):
    for i in range(3):
        _add(conn, f"Q{i}?", age_days=i)
    out = list_groups(conn, None)
    assert len(out["items"]) == 3
    assert out["counts"] == {"open": 3, "dismissed": 0}


def test_case_and_spacing_group_into_one(conn):
    _add(conn, "What is the refund window?", age_days=3)
    _add(conn, "  what is  the REFUND window? ", age_days=2)
    _add(conn, "What is the refund window?", age_days=1)
    (g,) = groups(conn, 30)
    assert g["count"] == 3
    assert g["question"] == "What is the refund window?"
    assert g["reason"] == "not_in_documents"
    assert g["feedback_reason"] is None
    assert g["id"].startswith("uq_")
    assert set(g) == {
        "id",
        "question",
        "count",
        "last_asked_at",
        "reason",
        "feedback_reason",
        "dismissal_reason",
        "dismissed_at",
        "count_since_dismissed",
        "may_be_answered",
    }
    assert (g["dismissed_at"], g["count_since_dismissed"]) == (None, 0)


def test_marked_wrong_carries_the_reason(conn):
    _add(conn, "Q?", abstained=False, rating="down", reason="wrong_source")
    (g,) = groups(conn, None)
    assert (g["reason"], g["feedback_reason"]) == ("marked_wrong", "wrong_source")


def test_unrated_and_thumbs_up_answers_are_not_listed(conn):
    _add(conn, "A?", abstained=False)
    _add(conn, "B?", abstained=False, rating="up")
    assert groups(conn, None) == []


def test_latest_event_reason_wins(conn):
    _add(conn, "Q?", age_days=5)
    _add(conn, "Q?", abstained=False, rating="down", reason="wrong", age_days=1)
    _add(conn, "R?", abstained=False, rating="down", reason="wrong", age_days=5)
    _add(conn, "R?", age_days=1)
    by_q = {g["question"]: g for g in groups(conn, 30)}
    assert by_q["Q?"]["reason"] == "marked_wrong"
    assert by_q["Q?"]["count"] == 2
    assert by_q["R?"]["reason"] == "not_in_documents"


def test_range_filters_events_before_counting(conn):
    _add(conn, "Old?", age_days=40)
    _add(conn, "Mixed?", age_days=40)
    _add(conn, "Mixed?", age_days=1)
    assert [(g["question"], g["count"]) for g in groups(conn, 30)] == [("Mixed?", 1)]
    assert len(groups(conn, 90)) == 2
    assert len(groups(conn, None)) == 2


def _dismiss(conn, key):
    conn.execute(
        "UPDATE unanswered_questions SET dismissed_at = now(),"
        " dismissal_reason = 'fixed' WHERE key = %s",
        (key,),
    )


def test_dismissed_filter_splits_the_list(conn):
    _add(conn, "Open?")
    _add(conn, "Hidden?")
    _dismiss(conn, "hidden?")

    assert [g["question"] for g in groups(conn, None)] == ["Open?"]
    assert [g["question"] for g in groups(conn, None, dismissed=False)] == ["Open?"]
    (g,) = groups(conn, None, dismissed=True)
    assert (g["question"], g["dismissal_reason"]) == ("Hidden?", "fixed")


def _uid(conn, key):
    return conn.execute(
        "SELECT public_id FROM unanswered_questions WHERE key = %s", (key,)
    ).fetchone()[0]


def test_dismiss_refused_needs_no_reason(conn):
    _add(conn, "Q?")
    dismiss(conn, _uid(conn, "q?"), DismissRequest())
    assert groups(conn, None) == []
    (g,) = groups(conn, None, dismissed=True)
    assert g["dismissal_reason"] is None


def test_dismiss_marked_wrong_requires_reason_and_stores_it(conn):
    _add(conn, "Q?", abstained=False, rating="down")
    uid = _uid(conn, "q?")
    with pytest.raises(ReasonRequired):
        dismiss(conn, uid, DismissRequest(note="only a note"))
    assert len(groups(conn, None)) == 1

    dismiss(conn, uid, DismissRequest(reason="fixed", note="docs updated"))
    assert conn.execute(
        "SELECT dismissal_reason, dismissal_note FROM unanswered_questions"
    ).fetchone() == ("fixed", "docs updated")


def test_dismiss_unknown_id(conn):
    with pytest.raises(NotFound):
        dismiss(conn, "uq_nope", DismissRequest())


def test_dismiss_leaves_answers_and_feedback_and_later_refusal_stays_hidden(conn):
    _add(conn, "Q?", abstained=False, rating="down", age_days=2)
    before = conn.execute(
        "SELECT (SELECT count(*) FROM answers), (SELECT count(*) FROM feedback)"
    ).fetchone()
    dismiss(conn, _uid(conn, "q?"), DismissRequest(reason="other"))
    assert (
        conn.execute(
            "SELECT (SELECT count(*) FROM answers), (SELECT count(*) FROM feedback)"
        ).fetchone()
        == before
    )

    _add(conn, " Q? ")  # refused again, spacing differs

    assert groups(conn, None) == []
    (g,) = groups(conn, None, dismissed=True)
    assert g["count"] == 2


def test_latest_event_decides_the_reason_rule(conn):
    _add(conn, "Q?", abstained=False, rating="down", age_days=3)
    _add(conn, "Q?", age_days=1)  # latest is a refusal
    dismiss(conn, _uid(conn, "q?"), DismissRequest())


def test_restore_returns_the_group_with_its_full_count(conn):
    _add(conn, "Q?", age_days=2)
    uid = _uid(conn, "q?")
    dismiss(conn, uid, DismissRequest(reason="fixed", note="n"))
    _add(conn, "q?")  # asked again while dismissed

    restore(conn, uid)

    (g,) = groups(conn, None)
    assert (g["count"], g["dismissal_reason"]) == (2, None)
    assert groups(conn, None, dismissed=True) == []


def test_restore_unknown_id(conn):
    with pytest.raises(NotFound):
        restore(conn, "uq_nope")


def _keys(conn):
    return [r[0] for r in conn.execute("SELECT key FROM unanswered_questions")]


def test_repeated_question_makes_one_row(conn):
    _add(conn, "Refund policy?")
    _add(conn, "  REFUND   policy? ")
    pid = _add(conn, "refund policy?", abstained=False)
    save_feedback(conn, FeedbackRequest(answer_id=pid, rating="down"))

    assert _keys(conn) == ["refund policy?"]
    (public_id,) = conn.execute("SELECT public_id FROM unanswered_questions").fetchone()
    assert public_id.startswith("uq_")


def test_row_only_for_refused_or_thumbs_down(conn):
    _add(conn, "Answered?", abstained=False)
    up = _add(conn, "Liked?", abstained=False)
    save_feedback(conn, FeedbackRequest(answer_id=up, rating="up"))
    _add(conn, "Wrong?", abstained=False, rating="down")

    assert _keys(conn) == ["wrong?"]


def test_unknown_answer_feedback_makes_no_row(conn):
    with pytest.raises(NotFound):
        save_feedback(conn, FeedbackRequest(answer_id="ans_nope", rating="down"))
    assert _keys(conn) == []


def test_counts_cover_both_states_whichever_is_listed(conn):
    _add(conn, "Open?")
    _add(conn, "Hidden?")
    _add(conn, "Hidden 2?")
    _dismiss(conn, "hidden?")
    _dismiss(conn, "hidden 2?")
    for dismissed in (False, True):
        assert list_groups(conn, None, dismissed)["counts"] == {
            "open": 1,
            "dismissed": 2,
        }
    assert list_groups(conn, None)["counts"] == {"open": 1, "dismissed": 2}


def test_counts_follow_the_range_and_are_zero_when_empty(conn):
    assert list_groups(conn, 30)["counts"] == {"open": 0, "dismissed": 0}
    _add(conn, "Old?", age_days=40)
    _add(conn, "Old hidden?", age_days=40)
    _dismiss(conn, "old hidden?")
    assert list_groups(conn, 30)["counts"] == {"open": 0, "dismissed": 0}
    assert list_groups(conn, 90, True)["counts"] == {"open": 1, "dismissed": 1}


def test_count_since_dismissed_counts_only_later_asks(conn):
    _add(conn, "Q?", age_days=5)
    _add(conn, "Q?", age_days=4)
    conn.execute(
        "UPDATE unanswered_questions SET dismissed_at = now() - interval '3 days'"
    )
    (g,) = groups(conn, None, True)
    assert (g["count"], g["count_since_dismissed"]) == (2, 0)
    assert g["dismissed_at"] is not None

    _add(conn, "Q?", age_days=1)
    _add(conn, "Q?", age_days=0)
    (g,) = groups(conn, None, True)
    assert (g["count"], g["count_since_dismissed"]) == (4, 2)


def test_count_since_dismissed_is_in_range_only(conn):
    _add(conn, "Q?", age_days=40)
    conn.execute(
        "UPDATE unanswered_questions SET dismissed_at = now() - interval '50 days'"
    )
    (g,) = groups(conn, None, True)
    assert g["count_since_dismissed"] == 1
    assert groups(conn, 30, True) == []


def _doc(conn, title="Doc"):
    return conn.execute(
        "INSERT INTO documents (public_id, content_hash, title, filename, connector)"
        " VALUES (%s, md5(random()::text) || md5(random()::text), %s, 'f.pdf', 'pdf')"
        " RETURNING id",
        (f"doc_{title}", title),
    ).fetchone()[0]


def test_upload_marks_rows_and_removes_none(conn):
    _add(conn, "Q1?", age_days=2)
    _add(conn, "Q2?", age_days=1)
    assert [g["may_be_answered"] for g in groups(conn, None)] == [False, False]

    _doc(conn)

    out = groups(conn, None)
    assert [g["may_be_answered"] for g in out] == [True, True]


def test_recheck_after_the_upload_clears_the_mark(conn):
    _add(conn, "Q1?", age_days=1)
    _doc(conn)
    conn.execute("UPDATE unanswered_questions SET last_rechecked_at = now()")

    (g,) = groups(conn, None)

    assert g["may_be_answered"] is False


def test_resolved_group_hidden_until_a_newer_failure(conn):
    _add(conn, "Q1?", age_days=1)
    doc_id = _doc(conn, "Leave policy")
    conn.execute(
        "UPDATE unanswered_questions SET resolved_at = now(),"
        " resolved_document_id = %s, resolved_document_title = 'Leave policy'",
        (doc_id,),
    )
    assert groups(conn, None) == []
    assert list_groups(conn, None)["counts"] == {"open": 0, "dismissed": 0}

    conn.execute("DELETE FROM documents WHERE id = %s", (doc_id,))
    assert groups(conn, None) == []  # deleting the document does not bring it back

    _add(conn, "Q1?")  # asked again and failed
    (g,) = groups(conn, None)
    assert g["question"] == "Q1?"
    assert g["count"] == 2


SCOPE = [{"id": "col_hr", "name": "HR"}]


def test_scoped_refusal_is_not_listed(conn):
    _add(conn, "Scoped?", scope=SCOPE)

    assert groups(conn, 30) == []


def test_scoped_refusal_does_not_count_towards_a_listed_question(conn):
    _add(conn, "Both?")
    _add(conn, "Both?", scope=SCOPE)

    (g,) = groups(conn, 30)
    assert g["count"] == 1


def test_thumbs_down_on_a_scoped_answer_still_counts(conn):
    _add(conn, "Down?", abstained=False, rating="down", reason="wrong", scope=SCOPE)

    (g,) = groups(conn, 30)
    assert g["reason"] == "marked_wrong"
