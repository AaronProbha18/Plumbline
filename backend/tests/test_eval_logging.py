import logging

import pytest

from plumbline.evals.runner import _isolated_db

pytestmark = pytest.mark.db

JUDGE = "plumbline.evals.judge"


@pytest.fixture
def restore_logging():
    """alembic's fileConfig changes process-wide logging; put it back."""
    root, judge = logging.getLogger(), logging.getLogger(JUDGE)
    saved = (root.handlers[:], root.level, root.disabled, judge.level, judge.disabled)
    yield
    root.handlers[:], root.level, root.disabled, judge.level, judge.disabled = saved


def test_eval_cli_keeps_warnings_after_migrating(
    database_url, monkeypatch, capfd, restore_logging
):
    """Calls the CLI's own `_isolated_db` on purpose, not the `migrate` fixture, so the
    test follows the real path; don't "clean it up" to use the fixture. capfd, not
    caplog: fileConfig removes caplog's root handler."""
    # the migration sizes the vector column from this; 8 keeps it env-independent
    # the migration sizes the vector column from this; 8 keeps it env-independent
    monkeypatch.setenv("PLUMBLINE_EMBEDDING_DIM", "8")
    log = logging.getLogger(JUDGE)
    with _isolated_db("logs", database_url):
        pass
    log.warning("kept after migrate")
    assert "kept after migrate" in capfd.readouterr().err
