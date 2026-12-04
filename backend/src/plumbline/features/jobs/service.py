"""Reading a background job's status through the `JobRunner` port."""

from plumbline.core.errors import NotFound
from plumbline.core.protocols import JobRunner


def status(runner: JobRunner, job_id: str) -> dict:
    """The job's public fields. Raises NotFound."""
    job = runner.status(job_id)
    if job is None:
        raise NotFound("Job not found")
    return job
