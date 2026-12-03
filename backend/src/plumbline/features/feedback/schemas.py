from typing import Literal

from pydantic import BaseModel, Field, model_validator


class FeedbackRequest(BaseModel):
    answer_id: str
    rating: Literal["up", "down"]
    reason: (
        Literal["wrong", "incomplete", "wrong_source", "should_have_answered", "other"]
        | None
    ) = None
    comment: str | None = Field(None, max_length=2000)

    @model_validator(mode="after")
    def reason_only_with_down(self):
        if self.reason is not None and self.rating != "down":
            raise ValueError("reason is only allowed with a thumbs down")
        return self
