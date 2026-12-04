"""Closed response sets stay in step with what closes them (CHECKs and producers)."""

import re

import psycopg
import pytest

pytestmark = pytest.mark.db


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def check_values(conn, table: str, column: str) -> set[str]:
    """The quoted values of the CHECK on `table.column`, from pg_get_constraintdef."""
    defs = [
        d
        for (d,) in conn.execute(
            "SELECT pg_get_constraintdef(oid) FROM pg_constraint"
            " WHERE contype = 'c' AND conrelid = %s::regclass",
            (table,),
        )
    ]
    # Postgres renders IN (...) as `col = ANY (ARRAY['a'::text, ...])`, and a
    # one-value IN as `col = 'a'::text`; either way the column is compared with `=`.
    # The feedback CHECK `reason IS NULL OR rating = 'down'` has no `reason = `.
    found = [d for d in defs if re.search(rf"\({column} = ", d)]
    assert len(found) == 1, (table, column, defs)
    return set(re.findall(r"'([^']*)'::text", found[0]))


@pytest.mark.parametrize(
    ("table", "column", "values"),
    [
        ("jobs", "kind", {"recheck_all"}),
        ("jobs", "state", {"queued", "running", "succeeded", "failed"}),
        (
            "feedback",
            "reason",
            {"wrong", "incomplete", "wrong_source", "should_have_answered", "other"},
        ),
        (
            "unanswered_questions",
            "dismissal_reason",
            {"fixed", "not_a_problem", "other"},
        ),
    ],
)
def test_check_matches_the_set(conn, table, column, values):
    assert check_values(conn, table, column) == values
