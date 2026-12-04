from fastapi import APIRouter

from plumbline.api.deps import Runner
from plumbline.features.jobs import service
from plumbline.features.jobs.schemas import JobResponse

router = APIRouter()


@router.get(
    "/jobs/{job_id}", response_model=JobResponse, response_model_exclude_unset=True
)
def get_job(job_id: str, runner: Runner) -> dict:
    return service.status(runner, job_id)
