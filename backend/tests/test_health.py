import pytest
from fastapi.testclient import TestClient

from plumbline.api.app import app


@pytest.mark.parametrize(
    ("value", "expected"), [("fake:chat", "fake:chat"), ("", None), (None, None)]
)
def test_health_reports_chat_model(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv("PLUMBLINE_LLM", raising=False)
    else:
        monkeypatch.setenv("PLUMBLINE_LLM", value)

    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "chat_model": expected}
