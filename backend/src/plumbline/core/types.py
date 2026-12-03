"""Shared field types for the response models."""

from datetime import datetime
from typing import Annotated

from pydantic import PlainSerializer, WithJsonSchema

# JSON text matches `jsonable_encoder` (`+00:00`, not Pydantic's `Z`); Python mode keeps
# the `datetime`. The serializer drops `format: date-time` from the output schema (checked
# in test_core_types.py), so `WithJsonSchema` puts it back.
IsoDatetime = Annotated[
    datetime,
    PlainSerializer(lambda v: v.isoformat(), return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "format": "date-time"}),
]
