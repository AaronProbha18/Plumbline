from pydantic import BaseModel

from plumbline.core.types import IsoDatetime


class RenameRequest(BaseModel):
    title: str


class ScopeCollection(BaseModel):
    id: str
    name: str


class ConversationSummaryResponse(BaseModel):
    conversation_id: str
    title: str
    updated_at: IsoDatetime  # the service already formats it with `.isoformat()`


class TurnCitation(BaseModel):
    document_id: str
    title: str
    locator: str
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
