from fastapi import APIRouter, HTTPException, Response

from plumbline.api.deps import Conn
from plumbline.feedback import FeedbackRequest, save_feedback

router = APIRouter()


@router.post("/feedback", status_code=204)
def post_feedback(request: FeedbackRequest, conn: Conn) -> Response:
    if not save_feedback(conn, request):
        raise HTTPException(404, "Answer not found")
    return Response(status_code=204)
