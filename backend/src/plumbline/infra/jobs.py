"""Background jobs: rows in `jobs`, run one at a time by a worker thread in this process."""

import logging
import threading
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from psycopg import Connection
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from plumbline.core.ids import new_public_id

log = logging.getLogger(__name__)

Progress = Callable[[int, int], None]
Handler = Callable[[Connection, dict, Progress], dict]

# The only texts a job's `error` ever holds; exception text can carry paths.
FAILED = "job failed"
INTERRUPTED = "interrupted by restart"

_ATTEMPTS = 3  # submit rounds before giving up on a row that keeps changing
_WAIT = 5  # seconds to wait for a pool connection, as `get_conn` does
# Startup must not hang while Postgres is down: each startup step gives up quickly.
STARTUP_DB_WAIT = 1
_ACTIVE = "state IN ('queued', 'running')"
_FINISHED = "state IN ('succeeded', 'failed')"
KEEP_FINISHED = 20  # finished rows kept per kind
_PUBLIC = (
    "kind", "state", "done", "total", "result", "error",
    "created_at", "started_at", "finished_at",
)  # fmt: skip


def prune_finished(conn: Connection, kind: str) -> None:
    """Delete the finished rows of `kind` older than the newest KEEP_FINISHED. Queued
    and running rows are never in the WHERE. Call it inside the transaction that
    finished a job, so the table never holds more than KEEP_FINISHED finished rows."""
    conn.execute(
        f"DELETE FROM jobs WHERE kind = %s AND {_FINISHED} AND id NOT IN ("
        f" SELECT id FROM jobs WHERE kind = %s AND {_FINISHED}"
        " ORDER BY finished_at DESC, id DESC LIMIT %s)",
        (kind, kind, KEEP_FINISHED),
    )


class _Stopping(Exception):
    """Raised inside a handler's progress call once the runner is shutting down."""


class InProcessJobRunner:
    """Implements `core.protocols.JobRunner`. One API process only: `recover_interrupted`
    fails every active job, so it must not run next to another process's live job.
    Each row records the `runner_id` of the process that queued it; `submit` fails an
    active row of any other id (a leftover of a previous process) before inserting."""

    def __init__(self, pool: ConnectionPool, handlers: dict[str, Handler]):
        self._pool = pool
        self._handlers = handlers
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="job")
        self._stopping = threading.Event()
        self._id = str(uuid.uuid4())  # one per process start

    def submit(self, kind: str, payload: dict) -> tuple[str, bool]:
        with self._pool.connection(timeout=_WAIT) as conn:
            for _ in range(_ATTEMPTS):
                row = conn.execute(
                    "INSERT INTO jobs (public_id, kind, payload, runner_id) VALUES (%s, %s, %s, %s)"
                    f" ON CONFLICT (kind) WHERE {_ACTIVE} DO NOTHING RETURNING public_id",
                    (new_public_id("job"), kind, Jsonb(payload), self._id),
                ).fetchone()
                if row:
                    self._executor.submit(self._run, row[0])
                    return row[0], True
                row = conn.execute(
                    f"SELECT public_id, runner_id FROM jobs WHERE kind = %s AND {_ACTIVE}",
                    (kind,),
                ).fetchone()
                if row and row[1] == self._id:
                    return row[0], False
                # A row of an earlier process (single-process assumption): fail it.
                if row:
                    with conn.transaction():
                        conn.execute(
                            "UPDATE jobs SET state = 'failed', error = %s, finished_at = now(),"
                            f" updated_at = now() WHERE public_id = %s AND {_ACTIVE}",
                            (INTERRUPTED, row[0]),
                        )
                        prune_finished(conn, kind)
                # Otherwise the active job finished between the statements. Insert again.
        raise RuntimeError(
            f"could not submit a {kind} job: its active row kept changing"
        )

    def status(self, job_id: str) -> dict | None:
        with self._pool.connection(timeout=_WAIT) as conn:
            row = conn.execute(
                f"SELECT public_id, {', '.join(_PUBLIC)} FROM jobs WHERE public_id = %s",
                (job_id,),
            ).fetchone()
        if row is None:
            return None
        return dict(zip(("id", *_PUBLIC), row, strict=True))

    def recover_interrupted(self) -> None:
        with (
            self._pool.connection(timeout=STARTUP_DB_WAIT) as conn,
            conn.transaction(),
        ):
            failed = conn.execute(
                "UPDATE jobs SET state = 'failed', error = %s, finished_at = now(),"
                f" updated_at = now() WHERE {_ACTIVE} RETURNING kind",
                (INTERRUPTED,),
            ).fetchall()
            for kind in {k for (k,) in failed}:
                prune_finished(conn, kind)

    def shutdown(self) -> None:
        """Stop the worker without waiting for a long job: the job stops at its next
        progress call and stays `running`, so the next start marks it failed."""
        self._stopping.set()
        self._executor.shutdown(wait=False, cancel_futures=True)

    def _run(self, job_id: str) -> None:
        with self._pool.connection(timeout=_WAIT) as conn:
            row = conn.execute(
                "UPDATE jobs SET state = 'running', started_at = now(), updated_at = now()"
                " WHERE public_id = %s RETURNING kind, payload",
                (job_id,),
            ).fetchone()
            kind, payload = row

            def progress(done: int, total: int) -> None:
                if self._stopping.is_set():
                    raise _Stopping
                conn.execute(
                    "UPDATE jobs SET done = %s, total = %s, updated_at = now()"
                    " WHERE public_id = %s",
                    (done, total, job_id),
                )

            try:
                result = self._handlers[kind](conn, payload, progress)
            except _Stopping:
                return
            except Exception:
                log.exception("job %s (%s) failed", job_id, kind)
                self._finish(conn, job_id, kind, "failed", None, FAILED)
            else:
                self._finish(conn, job_id, kind, "succeeded", result, None)

    @staticmethod
    def _finish(
        conn: Connection, job_id: str, kind: str, state: str, result, error
    ) -> None:
        try:
            with conn.transaction():
                conn.execute(
                    "UPDATE jobs SET state = %s, result = %s, error = %s, finished_at = now(),"
                    " updated_at = now() WHERE public_id = %s",
                    (state, None if result is None else Jsonb(result), error, job_id),
                )
                prune_finished(conn, kind)
        except Exception:  # the transaction rolled back: no open transaction to poison
            # The row stays `running`; the next submit or restart fails it.
            log.exception("job %s: could not record %s", job_id, state)
