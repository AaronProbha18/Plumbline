from pydantic import BaseModel


class CollectionRequest(BaseModel):
    name: str
