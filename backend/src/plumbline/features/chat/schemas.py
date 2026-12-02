from pydantic import BaseModel, field_validator


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]
    conversation_id: str | None = None
    scope: list[str] | None = None  # col_ public ids; None or [] = All documents

    @field_validator("messages")
    @classmethod
    def last_is_user_question(cls, messages: list[Message]) -> list[Message]:
        if (
            not messages
            or messages[-1].role != "user"
            or not messages[-1].content.strip()
        ):
            raise ValueError("last message must be a non-empty user message")
        return messages
