"""What retrieval returns, shared by the graph, the services and the retriever."""

from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: int  # internal; never sent to clients
    document_id: str  # public doc_<ULID>
    title: str
    locator: str
    text: str
    score: float  # cosine similarity, higher is closer
    filename: str = ""  # internal; recorded with answers, never sent to clients
