from datetime import datetime

from pydantic import BaseModel


class UploadResponse(BaseModel):
    document_id: str
    title: str
    connector: str
    chunks: int
    created: bool


class IndexedSample(BaseModel):
    filename: str
    document_id: str
    title: str
    connector: str
    chunks: int
    created: bool


class FailedSample(BaseModel):
    filename: str
    reason: str


class SamplesResponse(BaseModel):
    indexed: list[IndexedSample]
    failed: list[FailedSample]


class ReEmbedResponse(BaseModel):
    job_id: str


class DocumentCollection(BaseModel):
    id: str
    name: str


class DocumentResponse(BaseModel):
    document_id: str
    title: str
    connector: str
    created_at: datetime  # a raw datetime, written as before: `Z` for UTC
    collections: list[DocumentCollection]
