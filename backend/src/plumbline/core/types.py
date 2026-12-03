"""Shared field types for the response models."""

from datetime import datetime
from typing import Annotated

from pydantic import PlainSerializer, WithJsonSchema

# For a field the service already formats with `.isoformat()`: JSON text stays `+00:00`
# (matches `jsonable_encoder`), Python mode keeps the `datetime`. A field that holds a raw
# `datetime` stays plain `datetime`: Pydantic writes UTC as `Z`, as the old `-> dict`
# routes did. The serializer drops `format: date-time` from the output schema (checked in
# test_core_types.py), so `WithJsonSchema` puts it back.
IsoDatetime = Annotated[
    datetime,
    PlainSerializer(lambda v: v.isoformat(), return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "format": "date-time"}),
]
