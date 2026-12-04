from typing import Literal

from pydantic import BaseModel, Field, model_validator

from plumbline.core.vocab import FeedbackReason


class FeedbackRequest(BaseModel):
    answer_id: str
    rating: Literal["up", "down"]
    reason: FeedbackReason | None = None
    comment: str | None = Field(None, max_length=2000)

    @model_validator(mode="after")
    def reason_only_with_down(self):
        if self.reason is not None and self.rating != "down":
            raise ValueError("reason is only allowed with a thumbs down")
        return self
