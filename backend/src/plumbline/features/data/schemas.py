from pydantic import BaseModel


class DeleteEverythingRequest(BaseModel):
    confirm: str  # must equal "delete everything"; the service checks it
    include_documents: bool = False


class DeleteEverythingResponse(BaseModel):
    conversations: int
    answers: int
    feedback: int
    unanswered_questions: int
    jobs: int  # finished rows only
    documents: int  # 0 unless include_documents
