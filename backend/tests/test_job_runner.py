import json
import logging
import threading
import time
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
