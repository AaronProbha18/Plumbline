import pytest

from plumbline.core.errors import (
    Conflict,
    InvalidInput,
    PlumblineError,
    Unavailable,
    Unsupported,
)
from plumbline.features.collections.service import DuplicateName, InvalidName
from plumbline.features.conversations.service import InvalidTitle
from plumbline.features.unanswered.service import ReasonRequired
from plumbline.ingestion import UnsupportedFileType


@pytest.mark.parametrize(
    ("error", "base"),
    [
        (InvalidTitle, InvalidInput),
        (InvalidName, InvalidInput),
        (ReasonRequired, InvalidInput),
        (DuplicateName, Conflict),
        (UnsupportedFileType, Unsupported),
        (Unavailable, PlumblineError),
    ],
)
def test_request_errors_subclass_their_base(error, base):
    assert issubclass(error, base)
    assert issubclass(base, PlumblineError)


@pytest.mark.parametrize("error", [InvalidTitle, InvalidName, DuplicateName])
def test_value_error_still_matches(error):
    assert issubclass(error, ValueError)
