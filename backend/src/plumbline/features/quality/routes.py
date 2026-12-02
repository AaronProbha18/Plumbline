import os
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends

from plumbline.api.deps import get_connectors
from plumbline.connectors import FileConnector
from plumbline.graph import DEFAULT_THRESHOLD
from plumbline.quality import load_quality

router = APIRouter()


@router.get("/quality")
def quality() -> dict:
    default = Path(__file__).parents[4].parent / "evals/reports/latest.summary.json"
    path = os.environ.get("PLUMBLINE_EVAL_SUMMARY", default)
    return load_quality(
        Path(path),
        {
            "llm": os.environ.get("PLUMBLINE_LLM", ""),
            "embeddings": os.environ.get("PLUMBLINE_EMBEDDINGS", ""),
            "threshold": os.environ.get(
                "PLUMBLINE_ABSTAIN_THRESHOLD", DEFAULT_THRESHOLD
            ),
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
