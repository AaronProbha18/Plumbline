"""The HTTP contract is frozen by a fixture: the app split must not change it."""

import json
from pathlib import Path

from plumbline.api.app import app

FIXTURE = Path(__file__).parent / "fixtures" / "openapi.json"


def _canon(node):
    """Order-insensitive form: dict keys already are; lists are sorted by content."""
    if isinstance(node, dict):
        return {k: _canon(v) for k, v in node.items()}
    if isinstance(node, list):
        return sorted(
            (_canon(v) for v in node), key=lambda v: json.dumps(v, sort_keys=True)
        )
    return node


def test_openapi_matches_fixture():
    expected = json.loads(FIXTURE.read_text(encoding="utf-8"))

    assert _canon(app.openapi()) == _canon(expected)
