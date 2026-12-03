from typing import Literal

from pydantic import BaseModel, Field


class DismissRequest(BaseModel):
    reason: Literal["fixed", "not_a_problem", "other"] | None = None
    note: str | None = Field(default=None, max_length=500)
