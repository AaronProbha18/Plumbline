"""Closed sets shared across features, so each is defined once."""

from typing import Literal

FeedbackReason = Literal[
    "wrong", "incomplete", "wrong_source", "should_have_answered", "other"
]

ErrorCode = Literal[
    "embedding_model_mismatch",
    "embedding_dimension_mismatch",
    "embedding_provider_unavailable",
]
