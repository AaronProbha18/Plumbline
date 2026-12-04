from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class DismissRequest(BaseModel):
    reason: Literal["fixed", "not_a_problem", "other"] | None = None
    note: str | None = Field(default=None, max_length=500)


class RecheckAllRequest(BaseModel):
    days: int | None = None  # 7, 30, 90 or null; the service rejects the rest


class UnansweredItem(BaseModel):
    id: str
    question: str
    count: int
    last_asked_at: datetime
    reason: str
    feedback_reason: str | None
    dismissal_reason: str | None
    dismissed_at: datetime | None
    count_since_dismissed: int
    may_be_answered: bool


class UnansweredCounts(BaseModel):
    open: int
    dismissed: int


class UnansweredListResponse(BaseModel):
    items: list[UnansweredItem]
    counts: UnansweredCounts


class RecheckResponse(BaseModel):
    resolved: bool
    document_title: str | None = None  # only when resolved


class RecheckAllResponse(BaseModel):
    job_id: str
