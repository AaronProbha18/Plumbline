from datetime import datetime
from typing import Any

from pydantic import BaseModel


class JobResponse(BaseModel):
    id: str
    kind: str
    state: str
    done: int
    total: int
    result: dict[str, Any] | None  # its keys depend on `kind`
    error: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
