"""The HTTP contract is frozen by a fixture: the app split must not change it."""

import copy
import json
from pathlib import Path

from plumbline.api.app import app

FIXTURE = Path(__file__).parent / "fixtures" / "openapi.json"
# The document as it was before #109 gave the JSON routes response models.
BEFORE_109 = Path(__file__).parent / "fixtures" / "openapi.before-109.json"

# Routes without a JSON response body: the ones that return 204, and the SSE stream.
EXEMPT = {
    ("delete", "/collections/{collection_id}"),
    ("put", "/collections/{collection_id}/documents/{document_id}"),
    ("delete", "/collections/{collection_id}/documents/{document_id}"),
    ("delete", "/conversations/{conversation_id}"),
    ("delete", "/documents/{document_id}"),
    ("post", "/feedback"),
    ("post", "/unanswered/{unanswered_id}/dismiss"),
    ("post", "/unanswered/{unanswered_id}/restore"),
    ("post", "/chat"),
}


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


def _without_success_bodies(operation):
    """The operation without the `content` of its 2xx responses, which #109 fills in."""
    operation = copy.deepcopy(operation)
    for status, response in operation["responses"].items():
        if status.startswith("2"):
            response.pop("content", None)
    return operation


def test_openapi_only_gained_response_models_since_109():
    before = json.loads(BEFORE_109.read_text(encoding="utf-8"))
    current = json.loads(FIXTURE.read_text(encoding="utf-8"))

    for path, methods in before["paths"].items():
        for method, operation in methods.items():
            assert method in current["paths"].get(path, {}), f"{method} {path} is gone"
            assert _without_success_bodies(
                current["paths"][path][method]
            ) == _without_success_bodies(operation), f"{method} {path} changed"


def test_openapi_kept_every_schema_since_109():
    before = json.loads(BEFORE_109.read_text(encoding="utf-8"))
    current = json.loads(FIXTURE.read_text(encoding="utf-8"))

    for name, schema in before.get("components", {}).get("schemas", {}).items():
        assert current["components"]["schemas"].get(name) == schema, f"{name} changed"


def _names_a_model(schema):
    """A `$ref`, an array of them, or a `oneOf` of them."""
    if "$ref" in schema:
        return True
    if schema.get("type") == "array":
        return _names_a_model(schema["items"])
    return bool(schema.get("oneOf")) and all(_names_a_model(s) for s in schema["oneOf"])


def test_every_json_success_response_names_a_model():
    unnamed = set()
    for path, methods in app.openapi()["paths"].items():
        for method, operation in methods.items():
            bodies = [
                response["content"]["application/json"]["schema"]
                for status, response in operation["responses"].items()
                if status.startswith("2")
                and "application/json" in response.get("content", {})
            ]
            if not any(_names_a_model(b) for b in bodies):
                unnamed.add((method, path))

    assert unnamed == EXEMPT
