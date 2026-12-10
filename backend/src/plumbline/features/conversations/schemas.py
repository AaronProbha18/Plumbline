from datetime import datetime

from pydantic import BaseModel


class RenameRequest(BaseModel):
    title: str


class ScopeCollection(BaseModel):
    id: str
    name: str


class ConversationSummaryResponse(BaseModel):
    conversation_id: str
    title: str
    updated_at: datetime


class TurnCitation(BaseModel):
    id: str | None = None  # "c1"...; absent on answers saved before passages were kept
    document_id: str
    title: str
    locator: str
    text: str | None = None  # absent before passages were kept, or after delete
    indexed: bool


class ConversationTurn(BaseModel):
    answer_id: str
    question: str
    answer: str
    abstained: bool
    scope: list[ScopeCollection] | None
    citations: list[TurnCitation]


class ConversationResponse(BaseModel):
    conversation_id: str
    title: str
    scope: list[ScopeCollection] | None
    turns: list[ConversationTurn]
