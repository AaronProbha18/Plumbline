from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

JobKind = Literal["recheck_all", "starter_questions", "re_embed"]
JobState = Literal["queued", "running", "succeeded", "failed"]


class JobResponse(BaseModel):
    id: str
    kind: JobKind
    state: JobState
    done: int
    total: int
    result: dict[str, Any] | None  # its keys depend on `kind`
    error: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
