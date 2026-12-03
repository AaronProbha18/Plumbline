from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    chat_model: str | None


class ModelStatus(BaseModel):
    status: str
    reason: str | None
