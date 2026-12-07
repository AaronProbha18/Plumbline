import json
import threading
import time

import psycopg
import pytest
from fastapi.testclient import TestClient

from plumbline.api.app import app
from plumbline.api.deps import get_conn, get_job_runner
from plumbline.core.errors import INTERNALS

pytestmark = pytest.mark.db


@pytest.fixture
def client(job_runner, database_url):
    def conn():
        with psycopg.connect(database_url, autocommit=True) as c:
            yield c

    app.dependency_overrides[get_conn] = conn
    app.dependency_overrides[get_job_runner] = lambda: job_runner
    yield TestClient(app, raise_server_exceptions=False)
    app.dependency_overrides.clear()


def test_job_status_shape_and_result(client, job_runner, job_handlers):
    release, reported = threading.Event(), threading.Event()

    def handler(conn, payload, progress):
        progress(2, 5)
        reported.set()
        release.wait(5)
        return {"resolved": 1, "still": 1, "failed": []}

    job_handlers["recheck_all"] = handler
    job_id, _ = job_runner.submit("recheck_all", {"ids": []})
    assert reported.wait(5)

    running = client.get(f"/jobs/{job_id}")
    release.set()

    assert running.status_code == 200
    body = running.json()
    assert list(body) == [
        "id",
        "kind",
        "state",
        "done",
        "total",
        "result",
        "error",
        "created_at",
        "started_at",
        "finished_at",
    ]
    assert (body["id"], body["kind"]) == (job_id, "recheck_all")
    assert (body["state"], body["done"], body["total"]) == ("running", 2, 5)
    assert body["result"] is None and body["error"] is None
    assert body["started_at"] is not None and body["finished_at"] is None
    assert "payload" not in body


def test_a_starter_questions_job_reports_its_kind_and_result(
    client, job_runner, job_handlers
):
    job_handlers["starter_questions"] = lambda conn, payload, progress: {
        "documents": 1,
        "generated": 3,
        "kept": 2,
    }
    job_id, _ = job_runner.submit("starter_questions", {})
    deadline = time.monotonic() + 10
    while job_runner.status(job_id)["state"] in ("queued", "running"):
        assert time.monotonic() < deadline
        time.sleep(0.02)

    body = client.get(f"/jobs/{job_id}").json()

    assert (body["kind"], body["state"]) == ("starter_questions", "succeeded")
    assert body["result"] == {"documents": 1, "generated": 3, "kept": 2}


def test_failed_job_shows_a_fixed_error_and_no_internals(
    client, job_runner, job_handlers
):
    def handler(conn, payload, progress):
        raise RuntimeError(r"cannot open C:\Users\someone\data.txt and /srv/app/x.py")

    job_handlers["recheck_all"] = handler
    job_id, _ = job_runner.submit("recheck_all", {})
    deadline = time.monotonic() + 5
    while client.get(f"/jobs/{job_id}").json()["state"] != "failed":
        assert time.monotonic() < deadline
        time.sleep(0.02)

    r = client.get(f"/jobs/{job_id}")

    assert r.json()["error"] == "job failed"
    assert not INTERNALS.search(json.dumps(r.json()))


def test_unknown_job_is_404_without_details(client):
    r = client.get("/jobs/job_nope")

    assert (r.status_code, r.json()) == (404, {"detail": "Job not found"})


def test_other_endpoints_respond_while_a_job_is_held_mid_run(
    client, job_runner, job_handlers
):
    release, reported = threading.Event(), threading.Event()

    def handler(conn, payload, progress):
        progress(1, 2)
        reported.set()
        release.wait(5)
        return {}

    job_handlers["recheck_all"] = handler
    job_runner.submit("recheck_all", {})
    assert reported.wait(5)

    try:
        assert client.get("/health").status_code == 200
        assert client.get("/unanswered").status_code == 200
    finally:
        release.set()
