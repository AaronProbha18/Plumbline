from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]
    chat_model: str | None


class EmbeddingStatus(BaseModel):
    status: Literal["ok", "mismatch"]
    configured: str | None
    indexed: list[str]
    unrecorded: int
    pending_documents: int
    re_embed_job_id: str | None


class ModelStatus(BaseModel):
    status: Literal["active", "unavailable"]
    reason: str | None
