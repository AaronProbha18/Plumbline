from fastapi import APIRouter

from plumbline import model_status
from plumbline.api.deps import Cfg

router = APIRouter()


@router.get("/health")
def health(settings: Cfg) -> dict[str, str | None]:
    return {"status": "ok", "chat_model": settings.llm}


@router.get("/models/chat/status")
def chat_model_status(settings: Cfg, refresh: bool = False) -> dict[str, str | None]:
    return model_status.chat_status(settings, refresh)
