from fastapi import APIRouter, Response

from plumbline.api.deps import Conn
from plumbline.features.feedback import service
from plumbline.features.feedback.schemas import FeedbackRequest

router = APIRouter()


@router.post("/feedback", status_code=204)
def post_feedback(request: FeedbackRequest, conn: Conn) -> Response:
    service.save_feedback(conn, request)
    return Response(status_code=204)
