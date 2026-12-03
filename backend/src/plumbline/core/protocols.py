"""Ports that features depend on; the implementations live in `infra`."""

from typing import Protocol


class JobRunner(Protocol):
    def submit(self, kind: str, payload: dict) -> tuple[str, bool]:
        """Queue a job of `kind`. Returns `(job_id, created)`; `created` is False
        when a job of that kind was already queued or running and its id is returned."""
        ...

    def status(self, job_id: str) -> dict | None:
        """The job's public fields, or None for an unknown id."""
        ...
