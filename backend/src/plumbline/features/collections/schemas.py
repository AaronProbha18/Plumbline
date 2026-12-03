from pydantic import BaseModel


class CollectionRequest(BaseModel):
    name: str


class CollectionResponse(BaseModel):
    id: str
    name: str
    document_count: int
