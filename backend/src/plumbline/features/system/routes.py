import os

from fastapi import APIRouter

from plumbline import model_status

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str | None]:
    return {"status": "ok", "chat_model": os.environ.get("PLUMBLINE_LLM") or None}


@router.get("/models/chat/status")
def chat_model_status(refresh: bool = False) -> dict[str, str | None]:
    return model_status.chat_status(refresh)
