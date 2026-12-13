from fastapi import APIRouter

from plumbline.api.deps import Cfg, ChatStatus, EmbeddingModelStatus
from plumbline.features.system.schemas import (
    EmbeddingStatus,
    HealthResponse,
    ModelStatus,
)

router = APIRouter()


@router.get("/health", response_model=HealthResponse, response_model_exclude_unset=True)
def health(settings: Cfg) -> dict[str, str | None]:
    return {"status": "ok", "chat_model": settings.llm}


@router.get(
    "/models/chat/status",
    response_model=ModelStatus,
    response_model_exclude_unset=True,
)
def chat_model_status(status: ChatStatus) -> dict[str, str | None]:
    return status


@router.get(
    "/models/embeddings/status",
    response_model=EmbeddingStatus,
    response_model_exclude_unset=True,
)
def embedding_model_status(status: EmbeddingModelStatus) -> dict:
    return status
