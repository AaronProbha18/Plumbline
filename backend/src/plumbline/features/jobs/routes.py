from fastapi import APIRouter

from plumbline.api.deps import Runner
from plumbline.features.jobs import service

router = APIRouter()


@router.get("/jobs/{job_id}")
def get_job(job_id: str, runner: Runner) -> dict:
    return service.status(runner, job_id)
