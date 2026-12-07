"""Passage selection and parsing of the model's reply (pure; no database, no model)."""

from collections import Counter

import pytest

from plumbline.features.starter_questions.service import (
    MAX_LENGTH,
    MAX_QUESTIONS,
    parse_questions,
    pick_passages,
)

PASSAGES = [
    "Employees accrue 1.5 days of leave per month.",
    "Expense claims are due within 30 days of purchase.",
]
GOOD = "How many days of leave do employees accrue? [1]"


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (0, []),
        (1, [0]),
        (2, [0, 1]),
        (3, [0, 1, 2]),
        (4, [0, 1, 2, 3]),
        (10, [0, 2, 5, 7]),
        (20, [0, 5, 10, 15]),
    ],
)
def test_pick_passages(n, expected):
    assert pick_passages(n) == expected


def test_pick_passages_stay_in_range_and_at_most_four():
    for n in range(1, 200):
        picks = pick_passages(n)
        assert picks[0] == 0 and len(picks) <= 4 and max(picks) < n


def test_a_valid_line_is_kept_with_a_zero_based_index():
    assert parse_questions(GOOD, PASSAGES) == [
        (0, "How many days of leave do employees accrue?")
    ]
    assert parse_questions("When are expense claims due? [2]", PASSAGES) == [
        (1, "When are expense claims due?")
    ]


@pytest.mark.parametrize(
    "bad",
    [
        "Tag too high? [3]",
        "Tag zero? [0]",
        "Tag not a number? [x]",
        "Tag is a passage name? [Passage 1]",
        "No tag at all?",
        " [1]",
        "",
        "x" * (MAX_LENGTH + 1) + " [1]",
        # copied from a passage: same words, any case or spacing
        "Employees accrue 1.5 days of leave per month. [1]",
        "employees  accrue 1.5 DAYS of leave   per month. [2]",
        "Expense claims are due within 30 days [2]",
    ],
)
def test_bad_lines_are_dropped_and_the_good_one_stays(bad):
    reply = f"{bad}\n{GOOD}"

    assert [q for _, q in parse_questions(reply, PASSAGES)] == [
        "How many days of leave do employees accrue?"
    ]


def test_length_limit_is_inclusive():
    q = "q" * MAX_LENGTH

    assert parse_questions(f"{q} [1]", PASSAGES) == [(0, q)]
    assert MAX_LENGTH == 300  # the table's CHECK is a safety net behind this


def test_bullets_and_numbering_are_stripped():
    reply = "- First one? [1]\n* Second one? [2]\n3. Third one? [1]\n4) Fourth? [2]"

    assert [q for _, q in parse_questions(reply, PASSAGES)] == [
        "First one?",
        "Second one?",
        "Third one?",
    ]


def test_at_most_three_are_kept_in_reply_order():
    reply = "\n".join(f"Question {i}? [1]" for i in range(10))

    assert len(parse_questions(reply, PASSAGES)) == MAX_QUESTIONS
    assert parse_questions(reply, PASSAGES)[0] == (0, "Question 0?")


def test_a_repeated_question_is_kept_once_and_the_next_one_takes_its_slot():
    reply = "Same question? [1]\nsame   QUESTION? [2]\nOther one? [1]\nThird one? [2]"

    assert parse_questions(reply, PASSAGES) == [
        (0, "Same question?"),
        (0, "Other one?"),
        (1, "Third one?"),
    ]


def test_a_model_repeating_one_question_yields_one():
    assert len(parse_questions("\n".join(["Again? [1]"] * 5), PASSAGES)) == 1


def test_a_dropped_line_does_not_use_a_slot():
    reply = "Bad tag? [9]\nA? [1]\nB? [1]\nC? [1]"

    assert [q for _, q in parse_questions(reply, PASSAGES)] == ["A?", "B?", "C?"]


def test_a_leading_tag_is_accepted_like_a_trailing_one():
    reply = "[1] How many days of leave do employees accrue?\n[2]When are expense claims due?"

    assert parse_questions(reply, PASSAGES) == [
        (0, "How many days of leave do employees accrue?"),
        (1, "When are expense claims due?"),
    ]


def test_bullets_and_numbering_are_stripped_before_a_leading_tag():
    reply = "1. [2] First one?\n- [1] Second one?\n* [2] Third one?\n4) [1] Fourth?"

    assert parse_questions(reply, PASSAGES) == [
        (1, "First one?"),
        (0, "Second one?"),
        (1, "Third one?"),
    ]


@pytest.mark.parametrize(
    "bad",
    [
        "[1] Two tags? [2]",
        "[1] [2] Two leading?",
        "Two trailing? [1] [2]",
        "Same tag twice? [1] [1]",
        "Tag in the middle [1] of the line?",
        "[1]",
        "[1]   ",
        "[3] Leading tag too high?",
        "[0] Leading tag zero?",
        "[x] Leading tag not a number?",
        "[1] " + "x" * (MAX_LENGTH + 1),
        "[1] Employees accrue 1.5 days of leave per month.",
    ],
)
def test_leading_tag_rules_match_trailing_ones_and_mixed_tags_drop(bad):
    reply = f"{bad}\n{GOOD}"

    assert [q for _, q in parse_questions(reply, PASSAGES)] == [
        "How many days of leave do employees accrue?"
    ]


def test_a_repeat_is_dropped_whichever_end_the_tag_sits():
    reply = "Same question? [1]\n[2] same   QUESTION?\nOther one? [1]"

    assert parse_questions(reply, PASSAGES) == [
        (0, "Same question?"),
        (0, "Other one?"),
    ]


def test_the_app_gives_the_sweep_answerings_top_k(monkeypatch):
    from plumbline.api import app as app_module
    from plumbline.core.settings import Settings

    got = {}
    monkeypatch.setattr(
        app_module.starter_questions_service,
        "sweep",
        lambda conn, llm, retriever, threshold, top_k, progress: got.update(
            top_k=top_k
        ),
    )
    monkeypatch.setattr(app_module, "DEFAULT_TOP_K", 9)  # not the literal 5

    app_module._starter_questions_handler(Settings.from_env())(None, {}, None)

    assert got == {"top_k": 9}


def test_each_drop_reason_is_counted_once_in_order():
    reply = "\n".join(
        [
            "No tag at all?",  # no_tag
            "Two tags? [1] [2]",  # no_tag (not exactly one)
            "Tag in the middle [1] of it?",  # no_tag
            "Out of range? [9]",  # out_of_range
            "[2]",  # empty
            "x" * (MAX_LENGTH + 1) + " [1]",  # too_long
            "Employees accrue 1.5 days of leave per month. [1]",  # copied
            GOOD,  # kept
            GOOD.lower(),  # duplicate
        ]
    )
    drops = Counter()

    kept = parse_questions(reply, PASSAGES, drops)

    assert [q for _, q in kept] == ["How many days of leave do employees accrue?"]
    assert drops == Counter(
        no_tag=3, out_of_range=1, empty=1, too_long=1, copied=1, duplicate=1
    )


def test_a_line_counts_at_the_first_rule_that_drops_it():
    # out of range AND copied from a passage AND over-long: only the first rule counts
    reply = "Employees accrue 1.5 days of leave per month. [9]\n" + "x" * 400 + " [9]"
    drops = Counter()

    parse_questions(reply, PASSAGES, drops)

    assert drops == Counter(out_of_range=2)


def test_blank_lines_are_not_drops_and_counts_add_up():
    reply = "\n  \nWhat is one? [1]\n\nNo tag?\n- What is two? [2]\n[7] Bad?\n"
    drops = Counter()

    kept = parse_questions(reply, PASSAGES, drops)

    non_empty = [line for line in reply.splitlines() if line.strip()]
    assert len(kept) == 2
    assert sum(drops.values()) == 2  # no_tag + out_of_range; blanks are not counted
    assert len(kept) + sum(drops.values()) == len(non_empty)


def test_drops_is_optional_and_the_result_is_the_same():
    reply = f"{GOOD}\nNo tag?"

    assert parse_questions(reply, PASSAGES) == parse_questions(
        reply, PASSAGES, Counter()
    )
