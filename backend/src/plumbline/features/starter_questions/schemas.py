"""Response models of the starter-questions endpoint."""

from pydantic import BaseModel


class StarterQuestion(BaseModel):
    question: str
    document_id: str  # public doc_<ULID>
    document_title: str


class StarterQuestionsResponse(BaseModel):
    questions: list[StarterQuestion]
