from typing import Annotated

from fastapi import APIRouter, Query

from plumbline.api.deps import Conn
from plumbline.features.starter_questions import service
from plumbline.features.starter_questions.schemas import StarterQuestionsResponse

router = APIRouter()


@router.get(
    "/starter-questions",
    response_model=StarterQuestionsResponse,
    response_model_exclude_unset=True,
)
def list_starter_questions(
    conn: Conn, scope: Annotated[list[str] | None, Query()] = None
) -> dict:
    return service.list_questions(conn, scope)
