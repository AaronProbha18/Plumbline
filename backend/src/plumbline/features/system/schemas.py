from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]
    chat_model: str | None


class ModelStatus(BaseModel):
    status: Literal["active", "unavailable"]
    reason: str | None
