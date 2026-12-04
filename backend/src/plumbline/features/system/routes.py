from fastapi import APIRouter

from plumbline import model_status
from plumbline.api.deps import Cfg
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
def chat_model_status(settings: Cfg, refresh: bool = False) -> dict[str, str | None]:
    return model_status.chat_status(settings, refresh)
