from typing import Annotated

from fastapi import APIRouter, Depends

from plumbline.api.deps import Cfg, get_connectors
from plumbline.connectors import FileConnector
from plumbline.quality import load_quality

router = APIRouter()


@router.get("/quality")
def quality(settings: Cfg) -> dict:
    return load_quality(
        settings.eval_summary,
        {
            "llm": settings.llm or "",
            "embeddings": settings.embeddings or "",
            "threshold": settings.abstain_threshold,
        },
    )


@router.get("/connectors")
def connectors(
    connectors: Annotated[dict[str, FileConnector], Depends(get_connectors)],
) -> list[dict]:
    return [
        {
            "name": c.name,
            "extensions": list(c.extensions),
            "contract_version": c.contract_version,
            "builtin": type(c).__module__.startswith("plumbline.connectors.builtin."),
        }
        for c in sorted(connectors.values(), key=lambda c: c.name)
    ]
