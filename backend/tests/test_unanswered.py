import psycopg
import pytest

from plumbline.feedback import FeedbackRequest, record_answer, save_feedback
from plumbline.unanswered import (
    DismissRequest,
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


def _add(conn, question, *, abstained=True, rating=None, reason=None, age_days=0):
    pid = record_answer(
        conn,
        question,
        {"answer": "x", "citations": [], "abstained": abstained},
        chat_model="m",
        embedding_model="e",
        threshold=0.3,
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
    assert list_groups(conn, 30) == []


def test_case_and_spacing_group_into_one(conn):
    _add(conn, "What is the refund window?", age_days=3)
    _add(conn, "  what is  the REFUND window? ", age_days=2)
    _add(conn, "What is the refund window?", age_days=1)
    (g,) = list_groups(conn, 30)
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
    }


def test_marked_wrong_carries_the_reason(conn):
    _add(conn, "Q?", abstained=False, rating="down", reason="wrong_source")
    (g,) = list_groups(conn, None)
    assert (g["reason"], g["feedback_reason"]) == ("marked_wrong", "wrong_source")


def test_unrated_and_thumbs_up_answers_are_not_listed(conn):
    _add(conn, "A?", abstained=False)
    _add(conn, "B?", abstained=False, rating="up")
    assert list_groups(conn, None) == []


def test_latest_event_reason_wins(conn):
    _add(conn, "Q?", age_days=5)
    _add(conn, "Q?", abstained=False, rating="down", reason="wrong", age_days=1)
    _add(conn, "R?", abstained=False, rating="down", reason="wrong", age_days=5)
    _add(conn, "R?", age_days=1)
    by_q = {g["question"]: g for g in list_groups(conn, 30)}
    assert by_q["Q?"]["reason"] == "marked_wrong"
    assert by_q["Q?"]["count"] == 2
    assert by_q["R?"]["reason"] == "not_in_documents"


def test_range_filters_events_before_counting(conn):
    _add(conn, "Old?", age_days=40)
    _add(conn, "Mixed?", age_days=40)
    _add(conn, "Mixed?", age_days=1)
    assert [(g["question"], g["count"]) for g in list_groups(conn, 30)] == [
        ("Mixed?", 1)
    ]
    assert len(list_groups(conn, 90)) == 2
    assert len(list_groups(conn, None)) == 2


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

    assert [g["question"] for g in list_groups(conn, None)] == ["Open?"]
    assert [g["question"] for g in list_groups(conn, None, dismissed=False)] == [
        "Open?"
    ]
    (g,) = list_groups(conn, None, dismissed=True)
    assert (g["question"], g["dismissal_reason"]) == ("Hidden?", "fixed")


def _uid(conn, key):
    return conn.execute(
        "SELECT public_id FROM unanswered_questions WHERE key = %s", (key,)
    ).fetchone()[0]


def test_dismiss_refused_needs_no_reason(conn):
    _add(conn, "Q?")
    assert dismiss(conn, _uid(conn, "q?"), DismissRequest())
    assert list_groups(conn, None) == []
    (g,) = list_groups(conn, None, dismissed=True)
    assert g["dismissal_reason"] is None


def test_dismiss_marked_wrong_requires_reason_and_stores_it(conn):
    _add(conn, "Q?", abstained=False, rating="down")
    uid = _uid(conn, "q?")
    with pytest.raises(ReasonRequired):
        dismiss(conn, uid, DismissRequest(note="only a note"))
    assert len(list_groups(conn, None)) == 1

    assert dismiss(conn, uid, DismissRequest(reason="fixed", note="docs updated"))
    assert conn.execute(
        "SELECT dismissal_reason, dismissal_note FROM unanswered_questions"
    ).fetchone() == ("fixed", "docs updated")


def test_dismiss_unknown_id(conn):
    assert not dismiss(conn, "uq_nope", DismissRequest())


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

    assert list_groups(conn, None) == []
    (g,) = list_groups(conn, None, dismissed=True)
    assert g["count"] == 2


def test_latest_event_decides_the_reason_rule(conn):
    _add(conn, "Q?", abstained=False, rating="down", age_days=3)
    _add(conn, "Q?", age_days=1)  # latest is a refusal
    assert dismiss(conn, _uid(conn, "q?"), DismissRequest())


def test_restore_returns_the_group_with_its_full_count(conn):
    _add(conn, "Q?", age_days=2)
    uid = _uid(conn, "q?")
    dismiss(conn, uid, DismissRequest(reason="fixed", note="n"))
    _add(conn, "q?")  # asked again while dismissed

    assert restore(conn, uid)

    (g,) = list_groups(conn, None)
    assert (g["count"], g["dismissal_reason"]) == (2, None)
    assert list_groups(conn, None, dismissed=True) == []


def test_restore_unknown_id(conn):
    assert not restore(conn, "uq_nope")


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
    assert not save_feedback(conn, FeedbackRequest(answer_id="ans_nope", rating="down"))
    assert _keys(conn) == []
