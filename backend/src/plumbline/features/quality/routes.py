from typing import Annotated, Any

from fastapi import APIRouter, Depends

from plumbline.api.deps import Cfg, get_connectors
from plumbline.features.quality import service

router = APIRouter()


@router.get("/quality")
def quality(settings: Cfg) -> dict:
    return service.load_quality(
        settings.eval_summary,
        {
            "llm": settings.llm or "",
            "embeddings": settings.embeddings or "",
            "threshold": settings.abstain_threshold,
        },
    )


@router.get("/connectors")
def connectors(
    connectors: Annotated[dict[str, Any], Depends(get_connectors)],
) -> list[dict]:
    return service.list_connectors(connectors)
