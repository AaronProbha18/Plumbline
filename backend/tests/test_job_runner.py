import json
import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
from psycopg_pool import ConnectionPool

from plumbline.core.errors import INTERNALS
from plumbline.infra.jobs import InProcessJobRunner

pytestmark = pytest.mark.db


@pytest.fixture
def pool(migrate, database_url):
    migrate()
    with ConnectionPool(
        database_url, min_size=1, max_size=5, kwargs={"autocommit": True}
    ) as p:
        yield p


def _wait(runner, job_id, state):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        job = runner.status(job_id)
        if job["state"] == state:
            return job
        time.sleep(0.02)
    raise AssertionError(f"job stayed {runner.status(job_id)['state']}, not {state}")


@pytest.fixture
def make_runner(pool):
    runners = []

    def make(handlers):
        runners.append(InProcessJobRunner(pool, handlers))
        return runners[-1]

    yield make
    for r in runners:
        r.shutdown()


def test_progress_then_succeeded(make_runner):
    go, reported = threading.Event(), threading.Event()

    def handler(conn, payload, progress):
        progress(1, 3)
        reported.set()
        go.wait(5)
        return {"echo": payload["x"]}

    runner = make_runner({"recheck_all": handler})

    job_id, created = runner.submit("recheck_all", {"x": 7})
    assert job_id.startswith("job_") and created
    assert reported.wait(5)
    running = _wait(runner, job_id, "running")
    assert (running["done"], running["total"]) == (1, 3)
    assert running["started_at"] is not None and running["finished_at"] is None

    go.set()
    done = _wait(runner, job_id, "succeeded")
    assert done["result"] == {"echo": 7}
    assert done["error"] is None and done["finished_at"] is not None


def test_unknown_job_has_no_status(make_runner):
    assert make_runner({}).status("job_nope") is None


def test_raising_handler_fails_with_fixed_error_and_is_logged(make_runner, caplog):
    def handler(conn, payload, progress):
        raise RuntimeError("cannot read /srv/plumbline/secret.txt")

    runner = make_runner({"recheck_all": handler})

    with caplog.at_level(logging.ERROR, logger="plumbline.infra.jobs"):
        job_id, _ = runner.submit("recheck_all", {})
        job = _wait(runner, job_id, "failed")

    assert job["error"] == "job failed" and job["result"] is None
    assert not INTERNALS.search(json.dumps(job, default=str))
    logged = [r.exc_info[1] for r in caplog.records if r.exc_info]
    assert any("/srv/plumbline/secret.txt" in str(e) for e in logged)


def test_a_finished_job_frees_the_kind(make_runner):
    runner = make_runner({"recheck_all": lambda conn, payload, progress: {}})

    first, _ = runner.submit("recheck_all", {})
    _wait(runner, first, "succeeded")
    second, created = runner.submit("recheck_all", {})

    assert created and second != first


def test_recover_interrupted_fails_queued_and_running(make_runner, pool):
    runner = make_runner({})
    with pool.connection() as conn:
        for pid, state in [("job_q", "queued"), ("job_r", "running")]:
            conn.execute(
                "INSERT INTO jobs (public_id, kind, state, payload)"
                " VALUES (%s, 'recheck_all', %s, '{}')",
                (pid, state),
            )
            runner.recover_interrupted()
            job = runner.status(pid)
            assert job["state"] == "failed"
            assert job["error"] == "interrupted by restart"
            assert job["finished_at"] is not None


def test_two_concurrent_submits_create_one_job(make_runner, pool):
    release = threading.Event()
    runner = make_runner(
        {"recheck_all": lambda conn, payload, progress: release.wait(5) and {}}
    )
    barrier = threading.Barrier(2)

    def submit(_):
        barrier.wait()
        return runner.submit("recheck_all", {})

    with ThreadPoolExecutor(2) as ex:
        results = list(ex.map(submit, range(2)))
    release.set()

    assert results[0][0] == results[1][0]
    assert sorted(created for _, created in results) == [False, True]
    with pool.connection() as conn:
        assert conn.execute("SELECT count(*) FROM jobs").fetchone() == (1,)


def test_shutdown_stops_a_running_job_at_its_next_progress_call(make_runner):
    started = threading.Event()
    stopped = threading.Event()

    def handler(conn, payload, progress):
        started.set()
        try:
            while True:
                progress(0, 1)
                time.sleep(0.01)
        finally:
            stopped.set()

    runner = make_runner({"recheck_all": handler})
    job_id, _ = runner.submit("recheck_all", {})
    assert started.wait(5)

    runner.shutdown()

    assert stopped.wait(5)
    assert runner.status(job_id)["state"] == "running"  # failed by the next start


def _insert(pool, public_id, state, runner_id):
    with pool.connection() as conn:
        conn.execute(
            "INSERT INTO jobs (public_id, kind, state, payload, runner_id)"
            " VALUES (%s, 'recheck_all', %s, '{}', %s)",
            (public_id, state, runner_id),
        )


@pytest.mark.parametrize("state", ["queued", "running"])
@pytest.mark.parametrize(
    "runner_id", [None, str(uuid.uuid4())], ids=["no-owner", "other-owner"]
)
def test_submit_fails_an_active_row_of_another_process(
    make_runner, pool, state, runner_id
):
    _insert(pool, "job_old", state, runner_id)
    runner = make_runner({"recheck_all": lambda conn, payload, progress: {}})

    job_id, created = runner.submit("recheck_all", {})

    old = runner.status("job_old")
    assert (old["state"], old["error"]) == ("failed", "interrupted by restart")
    assert old["finished_at"] is not None
    assert created and job_id != "job_old"
    _wait(runner, job_id, "succeeded")


def test_submit_returns_the_active_job_of_this_process(make_runner):
    release = threading.Event()
    runner = make_runner(
        {"recheck_all": lambda conn, payload, progress: release.wait(5) and {}}
    )

    first, _ = runner.submit("recheck_all", {})
    again, created = runner.submit("recheck_all", {})  # still queued or running
    release.set()

    assert again == first and not created
    assert runner.status(first)["error"] is None


def test_submit_gives_up_after_three_attempts():
    class Conn:
        def execute(self, *args):
            return self

        def fetchone(self):
            return None  # the insert conflicts, then the active row is gone

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    class Pool:
        calls = 0

        def connection(self, timeout):
            return Conn()

    runner = InProcessJobRunner(Pool(), {})
    try:
        with pytest.raises(RuntimeError, match="kept changing"):
            runner.submit("recheck_all", {})
    finally:
        runner.shutdown()


def test_a_failed_final_update_is_logged_and_does_not_raise(make_runner, pool, caplog):
    def handler(conn, payload, progress):
        # Break the final update only: the row now violates a CHECK when it is set.
        conn.execute(
            "ALTER TABLE jobs ADD CONSTRAINT never CHECK (state <> 'succeeded')"
        )
        return {}

    runner = make_runner({"recheck_all": handler})
    try:
        with caplog.at_level(logging.ERROR, logger="plumbline.infra.jobs"):
            job_id, _ = runner.submit("recheck_all", {})
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and not caplog.records:
                time.sleep(0.02)
        assert any(
            "could not record succeeded" in r.getMessage() for r in caplog.records
        )
        assert runner.status(job_id)["state"] == "running"  # heals on the next submit
    finally:
        with pool.connection() as conn:
            conn.execute("ALTER TABLE jobs DROP CONSTRAINT IF EXISTS never")


def _finished(pool, kind, count):
    """`count` finished rows, `job_<kind>_old1` the newest, `_old<count>` the oldest."""
    with pool.connection() as conn:
        conn.execute(
            "INSERT INTO jobs (public_id, kind, state, payload, finished_at)"
            " SELECT %s || i, %s, 'succeeded', '{}',"
            " now() - make_interval(mins => i) FROM generate_series(1, %s) AS i",
            (f"job_{kind}_old", kind, count),
        )


def _finished_ids(pool, kind="recheck_all"):
    with pool.connection() as conn:
        return {
            pid
            for (pid,) in conn.execute(
                "SELECT public_id FROM jobs WHERE kind = %s"
                " AND state IN ('succeeded', 'failed')",
                (kind,),
            )
        }


def _raise(conn, payload, progress):
    raise RuntimeError("boom")


@pytest.mark.parametrize(
    ("handler", "state"),
    [
        (lambda conn, payload, progress: {}, "succeeded"),
        (_raise, "failed"),
    ],
    ids=["succeeded", "failed"],
)
def test_finishing_a_job_keeps_the_20_newest_finished_of_its_kind(
    make_runner, pool, handler, state
):
    _finished(pool, "recheck_all", 20)
    _finished(pool, "starter_questions", 25)
    with pool.connection() as conn:
        conn.execute(
            "INSERT INTO jobs (public_id, kind, state, payload)"
            " VALUES ('job_active', 'starter_questions', 'queued', '{}')"
        )
    runner = make_runner({"recheck_all": handler})

    job_id, _ = runner.submit("recheck_all", {})
    _wait(runner, job_id, state)

    ids = _finished_ids(pool)
    assert len(ids) == 20 and job_id in ids
    assert "job_recheck_all_old20" not in ids and "job_recheck_all_old1" in ids
    assert len(_finished_ids(pool, "starter_questions")) == 25  # other kind untouched
    assert runner.status("job_active")["state"] == "queued"


def test_failing_a_stale_row_at_submit_prunes(make_runner, pool):
    _finished(pool, "recheck_all", 20)
    _insert(pool, "job_stale", "running", None)
    release = threading.Event()
    runner = make_runner(
        {"recheck_all": lambda conn, payload, progress: release.wait(5) and {}}
    )

    job_id, _ = runner.submit("recheck_all", {})

    ids = _finished_ids(pool)
    release.set()
    assert len(ids) == 20 and "job_stale" in ids and "job_recheck_all_old20" not in ids
    assert runner.status(job_id)["state"] in ("queued", "running")


def test_recover_interrupted_prunes_finished_rows(make_runner, pool):
    _finished(pool, "recheck_all", 20)
    _insert(pool, "job_running", "running", None)

    make_runner({}).recover_interrupted()

    ids = _finished_ids(pool)
    assert (
        len(ids) == 20 and "job_running" in ids and "job_recheck_all_old20" not in ids
    )
