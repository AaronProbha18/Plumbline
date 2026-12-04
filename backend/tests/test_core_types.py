import json
from datetime import UTC, datetime, timedelta, timezone

import pytest
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

from plumbline.core.types import IsoDatetime


class Stamped(BaseModel):
    at: IsoDatetime


UTC_TIME = datetime(2026, 1, 2, 3, 4, 5, 123456, tzinfo=UTC)
OFFSET_TIME = datetime(
    2026, 1, 2, 3, 4, 5, tzinfo=timezone(timedelta(hours=5, minutes=30))
)


@pytest.mark.parametrize("value", [UTC_TIME, OFFSET_TIME])
def test_json_text_equals_jsonable_encoder(value):
    assert json.loads(Stamped(at=value).model_dump_json()) == {
        "at": jsonable_encoder(value)
    }
    assert jsonable_encoder(UTC_TIME).endswith("+00:00")


def test_model_dump_in_python_mode_is_a_datetime():
    assert Stamped(at=UTC_TIME).model_dump() == {"at": UTC_TIME}


@pytest.mark.parametrize("mode", ["serialization", "validation"])
def test_json_schema_is_a_date_time_string(mode):
    schema = Stamped.model_json_schema(mode=mode)["properties"]["at"]

    assert (schema["type"], schema["format"]) == ("string", "date-time")
