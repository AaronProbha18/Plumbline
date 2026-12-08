from plumbline.core.retrieval import RetrievedChunk, Scope


class FakeRetriever:
    """A `Retriever` that returns `chunks[:top_k]` and records every call."""

    def __init__(self, chunks: list[RetrievedChunk] = ()):
        self.chunks = list(chunks)
        self.calls: list[tuple[str, Scope, int]] = []

    def retrieve(self, question: str, scope: Scope, top_k: int) -> list[RetrievedChunk]:
        self.calls.append((question, scope, top_k))
        return self.chunks[:top_k]
