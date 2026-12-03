from typing import Literal

from pydantic import BaseModel, Field


class DismissRequest(BaseModel):
    reason: Literal["fixed", "not_a_problem", "other"] | None = None
    note: str | None = Field(default=None, max_length=500)


class RecheckAllRequest(BaseModel):
    days: int | None = None  # 7, 30, 90 or null; the service rejects the rest
