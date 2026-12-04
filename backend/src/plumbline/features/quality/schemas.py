from typing import Annotated, Literal

from pydantic import BaseModel, Field

EvalResult = Literal["PASS", "FAIL"]


class NotMeasured(BaseModel):
    state: Literal["not_measured"]
    eval_command: str


class QualityModels(BaseModel):
    chat: str
    embeddings: str
    judge: str


class ConnectorMetrics(BaseModel):
    correctness: int | float
    faithfulness: int | float
    abstention: int | float


class ConnectorQuality(BaseModel):
    result: EvalResult
    failed: list[str]
    metrics: ConnectorMetrics
    # Both or neither: summaries written before the counts existed lack them.
    answerable_questions: int | None = None
    unanswerable_questions: int | None = None


class Measured(BaseModel):
    state: Literal["measured"]
    result: EvalResult
    run_at: str  # the summary's text, passed through as written
    models: QualityModels
    threshold: int | float
    config_matches: bool
    config_differences: list[str]
    connectors: dict[str, ConnectorQuality]


QualityResponse = Annotated[NotMeasured | Measured, Field(discriminator="state")]


class ConnectorResponse(BaseModel):
    name: str
    extensions: list[str]
    contract_version: int
    builtin: bool
