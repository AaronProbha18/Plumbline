from fastapi import APIRouter

from plumbline.api.deps import Cfg, ChatStatus
from plumbline.features.system.schemas import HealthResponse, ModelStatus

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
