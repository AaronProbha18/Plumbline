"""What retrieval takes and returns, shared by the graph, the services and the retriever."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Scope:
    """Which documents a search covers: `None` is all of them, a tuple of internal
    collection ids only documents in those collections (`()` is none)."""

    collection_ids: tuple[int, ...] | None = None


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: int  # internal; never sent to clients
    document_id: str  # public doc_<ULID>
    title: str
    locator: str
    text: str
    score: float  # cosine similarity, higher is closer
    filename: str = ""  # internal; recorded with answers, never sent to clients
